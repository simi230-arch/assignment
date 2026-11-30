import threading
import time
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import SyncModel, ThreadModel, TransactionModel, AuditRecord

sync_execution_events = []
thread_receiver_info = {}


@receiver(post_save, sender=SyncModel)
def sync_model_receiver(sender, instance, created, **kwargs):
    sync_execution_events.append({
        'stage': 'receiver_started',
        'timestamp': time.time(),
        'instance_name': instance.name
    })
    time.sleep(0.1)
    sync_execution_events.append({
        'stage': 'receiver_completed',
        'timestamp': time.time(),
        'instance_name': instance.name
    })


@receiver(post_save, sender=ThreadModel)
def thread_model_receiver(sender, instance, created, **kwargs):
    thread_receiver_info['receiver_thread_id'] = threading.get_ident()
    thread_receiver_info['receiver_thread_name'] = threading.current_thread().name


@receiver(post_save, sender=TransactionModel)
def transaction_model_receiver(sender, instance, created, **kwargs):
    if created:
        connection = transaction.get_connection()
        AuditRecord.objects.create(
            name=f'audit_for_{instance.name}',
            in_atomic_block=connection.in_atomic_block
        )
