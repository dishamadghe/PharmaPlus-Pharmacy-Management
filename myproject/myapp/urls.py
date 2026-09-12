from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('medicines/', views.medicine_list_view, name='medicine_list'),
    path('add-medicine/', views.add_medicine_view, name='add_medicine'),
    path('update-medicine/<int:pk>/', views.update_medicine_view, name='update_medicine'),
    path('delete-medicine/<int:pk>/', views.delete_medicine_view, name='delete_medicine'),
    path('substitutes/<int:pk>/', views.generic_substitute_view, name='generic_substitutes'),
    path('damaged-stock/', views.damaged_stock_view, name='damaged_stock'),
    path('pos-billing/', views.pos_billing_view, name='pos_billing'),
    path('invoice/<int:bill_id>/', views.invoice_view, name='invoice'),
]