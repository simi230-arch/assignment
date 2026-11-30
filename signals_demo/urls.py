from django.urls import path
from . import views

urlpatterns = [
    path('', views.signals_overview_view, name='signals_overview'),
    path('synchronous/', views.signals_synchronous_view, name='signals_synchronous'),
    path('thread/', views.signals_thread_view, name='signals_thread'),
    path('transaction/', views.signals_transaction_view, name='signals_transaction'),
]
