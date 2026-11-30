from django.db import models


class SyncModel(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)


class ThreadModel(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)


class TransactionModel(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)


class AuditRecord(models.Model):
    name = models.CharField(max_length=100)
    in_atomic_block = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
