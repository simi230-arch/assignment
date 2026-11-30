import threading
import time
from django.db import transaction
from django.http import JsonResponse
from .models import SyncModel, ThreadModel, TransactionModel, AuditRecord
from .signals import sync_execution_events, thread_receiver_info


def signals_overview_view(request):
    data = {
        'title': 'Django Signals Demonstrations',
        'available_endpoints': {
            'synchronous_demonstration': '/signals/synchronous/',
            'thread_demonstration': '/signals/thread/',
            'transaction_demonstration': '/signals/transaction/',
        },
        'summaries': {
            'question_1': 'By default, Django signals execute synchronously. The caller waits for the receiver to finish before continuing.',
            'question_2': 'By default, Django signals execute in the same thread as the caller.',
            'question_3': 'By default, Django signals participate in the caller active transaction state (autocommit by default, or within transaction.atomic()).',
        }
    }
    return JsonResponse(data, json_dumps_params={'indent': 2})


def signals_synchronous_view(request):
    sync_execution_events.clear()
    caller_start = time.time()
    sync_execution_events.append({
        'stage': 'caller_before_save',
        'timestamp': caller_start,
        'instance_name': 'sync_demo'
    })

    instance = SyncModel.objects.create(name=f'sync_{int(caller_start * 1000)}')

    caller_end = time.time()
    sync_execution_events.append({
        'stage': 'caller_after_save',
        'timestamp': caller_end,
        'instance_name': instance.name
    })

    caller_before = next(e['timestamp'] for e in sync_execution_events if e['stage'] == 'caller_before_save')
    receiver_start = next(e['timestamp'] for e in sync_execution_events if e['stage'] == 'receiver_started')
    receiver_end = next(e['timestamp'] for e in sync_execution_events if e['stage'] == 'receiver_completed')
    caller_after = next(e['timestamp'] for e in sync_execution_events if e['stage'] == 'caller_after_save')

    sequence_valid = caller_before < receiver_start < receiver_end < caller_after
    receiver_duration = receiver_end - receiver_start
    caller_total_duration = caller_end - caller_start

    response_data = {
        'question': 'By default, are Django signals executed synchronously or asynchronously?',
        'conclusion': 'Django signals execute synchronously by default.',
        'execution_sequence': [
            {'stage': e['stage'], 'timestamp': e['timestamp']}
            for e in sync_execution_events
        ],
        'metrics': {
            'caller_total_duration_seconds': round(caller_total_duration, 4),
            'receiver_duration_seconds': round(receiver_duration, 4),
            'receiver_completed_before_caller_resumed': receiver_end <= caller_after,
            'is_synchronous': sequence_valid,
        }
    }
    return JsonResponse(response_data, json_dumps_params={'indent': 2})


def signals_thread_view(request):
    thread_receiver_info.clear()
    caller_thread_id = threading.get_ident()
    caller_thread_name = threading.current_thread().name

    instance = ThreadModel.objects.create(name=f'thread_{caller_thread_id}')

    receiver_thread_id = thread_receiver_info.get('receiver_thread_id')
    receiver_thread_name = thread_receiver_info.get('receiver_thread_name')
    threads_match = (caller_thread_id == receiver_thread_id)

    response_data = {
        'question': 'Do Django signals run in the same thread as the caller?',
        'conclusion': 'Django signals run in the same thread as the caller by default.',
        'caller_thread': {
            'thread_id': caller_thread_id,
            'thread_name': caller_thread_name,
        },
        'receiver_thread': {
            'thread_id': receiver_thread_id,
            'thread_name': receiver_thread_name,
        },
        'threads_match': threads_match,
    }
    return JsonResponse(response_data, json_dumps_params={'indent': 2})


def signals_transaction_view(request):
    scenario_a_name = f'atomic_{int(time.time() * 1000)}'
    scenario_a_exception_caught = False

    try:
        with transaction.atomic():
            TransactionModel.objects.create(name=scenario_a_name)
            raise RuntimeError('Forced rollback to verify transaction behavior')
    except RuntimeError:
        scenario_a_exception_caught = True

    scenario_a_model_persisted = TransactionModel.objects.filter(name=scenario_a_name).exists()
    scenario_a_audit_persisted = AuditRecord.objects.filter(name=f'audit_for_{scenario_a_name}').exists()
    scenario_a_both_rolled_back = (not scenario_a_model_persisted) and (not scenario_a_audit_persisted)

    scenario_b_name = f'autocommit_{int(time.time() * 1000)}'
    connection = transaction.get_connection()
    caller_in_atomic_before = connection.in_atomic_block
    caller_autocommit_enabled = connection.get_autocommit()

    TransactionModel.objects.create(name=scenario_b_name)

    scenario_b_model_persisted = TransactionModel.objects.filter(name=scenario_b_name).exists()
    scenario_b_audit_record = AuditRecord.objects.filter(name=f'audit_for_{scenario_b_name}').first()
    scenario_b_audit_persisted = scenario_b_audit_record is not None
    receiver_in_atomic_block = scenario_b_audit_record.in_atomic_block if scenario_b_audit_record else None
    scenario_b_both_committed = scenario_b_model_persisted and scenario_b_audit_persisted

    response_data = {
        'question': 'By default, do Django signals run in the same database transaction as the caller?',
        'conclusion': 'Django signals participate in the caller transaction context. Under autocommit, changes commit immediately; inside transaction.atomic(), receiver operations share the transaction and roll back together with the caller.',
        'scenario_a_explicit_atomic_block': {
            'description': 'Model saved inside transaction.atomic() with an exception raised',
            'exception_caught': scenario_a_exception_caught,
            'model_record_persisted': scenario_a_model_persisted,
            'audit_record_persisted': scenario_a_audit_persisted,
            'both_records_rolled_back': scenario_a_both_rolled_back,
        },
        'scenario_b_default_autocommit': {
            'description': 'Model saved without transaction.atomic() in default autocommit mode',
            'caller_autocommit_enabled': caller_autocommit_enabled,
            'caller_in_atomic_block': caller_in_atomic_before,
            'receiver_in_atomic_block': receiver_in_atomic_block,
            'model_record_persisted': scenario_b_model_persisted,
            'audit_record_persisted': scenario_b_audit_persisted,
            'both_records_committed_independently': scenario_b_both_committed,
        }
    }
    return JsonResponse(response_data, json_dumps_params={'indent': 2})
