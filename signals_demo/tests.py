import threading
import time
from django.db import transaction
from django.test import TestCase, TransactionTestCase, Client
from .models import SyncModel, ThreadModel, TransactionModel, AuditRecord
from .signals import sync_execution_events, thread_receiver_info


class SignalsSynchronousTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_receiver_executes_synchronously_and_caller_waits(self):
        sync_execution_events.clear()
        caller_start = time.time()
        sync_execution_events.append({
            'stage': 'caller_before_save',
            'timestamp': caller_start,
            'instance_name': 'sync_test'
        })

        instance = SyncModel.objects.create(name='sync_test')

        caller_end = time.time()
        sync_execution_events.append({
            'stage': 'caller_after_save',
            'timestamp': caller_end,
            'instance_name': instance.name
        })

        stages = [e['stage'] for e in sync_execution_events]
        self.assertEqual(stages, [
            'caller_before_save',
            'receiver_started',
            'receiver_completed',
            'caller_after_save'
        ])

        caller_before = sync_execution_events[0]['timestamp']
        receiver_start = sync_execution_events[1]['timestamp']
        receiver_end = sync_execution_events[2]['timestamp']
        caller_after = sync_execution_events[3]['timestamp']

        self.assertLess(caller_before, receiver_start)
        self.assertLess(receiver_start, receiver_end)
        self.assertLessEqual(receiver_end, caller_after)

    def test_synchronous_view_endpoint(self):
        response = self.client.get('/signals/synchronous/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['metrics']['is_synchronous'])
        self.assertTrue(data['metrics']['receiver_completed_before_caller_resumed'])


class SignalsThreadTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_receiver_runs_in_caller_thread(self):
        thread_receiver_info.clear()
        caller_thread_id = threading.get_ident()

        ThreadModel.objects.create(name='thread_test')

        receiver_thread_id = thread_receiver_info.get('receiver_thread_id')
        self.assertIsNotNone(receiver_thread_id)
        self.assertEqual(caller_thread_id, receiver_thread_id)

    def test_thread_view_endpoint(self):
        response = self.client.get('/signals/thread/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['threads_match'])
        self.assertEqual(data['caller_thread']['thread_id'], data['receiver_thread']['thread_id'])


class SignalsTransactionTest(TransactionTestCase):
    def setUp(self):
        self.client = Client()

    def test_receiver_participates_in_caller_atomic_transaction(self):
        test_name = 'atomic_test_item'
        try:
            with transaction.atomic():
                TransactionModel.objects.create(name=test_name)
                raise RuntimeError('Force rollback')
        except RuntimeError:
            pass

        self.assertFalse(TransactionModel.objects.filter(name=test_name).exists())
        self.assertFalse(AuditRecord.objects.filter(name=f'audit_for_{test_name}').exists())

    def test_default_autocommit_behavior_without_atomic_block(self):
        test_name = 'autocommit_test_item'
        connection = transaction.get_connection()
        self.assertFalse(connection.in_atomic_block)

        TransactionModel.objects.create(name=test_name)

        self.assertTrue(TransactionModel.objects.filter(name=test_name).exists())
        audit = AuditRecord.objects.filter(name=f'audit_for_{test_name}').first()
        self.assertIsNotNone(audit)
        self.assertFalse(audit.in_atomic_block)

    def test_transaction_view_endpoint(self):
        response = self.client.get('/signals/transaction/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['scenario_a_explicit_atomic_block']['both_records_rolled_back'])
        self.assertTrue(data['scenario_b_default_autocommit']['both_records_committed_independently'])


class SignalsOverviewTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_overview_view_endpoint(self):
        response = self.client.get('/signals/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('available_endpoints', data)
        self.assertIn('/signals/synchronous/', data['available_endpoints'].values())
        self.assertIn('/signals/thread/', data['available_endpoints'].values())
        self.assertIn('/signals/transaction/', data['available_endpoints'].values())
