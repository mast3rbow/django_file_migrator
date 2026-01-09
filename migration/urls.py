"""URL configuration for the migration application."""
from django.urls import path
from migration import views

app_name = 'migration'

urlpatterns = [
    # Customer management
    path('customers/', views.list_customers, name='customers'),
    path('customers/create/', views.create_customer, name='create_customer'),
    
    # Customer dashboard
    path('customer/<slug:customer_slug>/', views.dashboard, name='dashboard'),
    
    # Connections
    path('customer/<slug:customer_slug>/connect/dropbox/', views.connect_dropbox, name='connect_dropbox'),
    
    # SharePoint connection (3-step process)
    path('customer/<slug:customer_slug>/connect/sharepoint/step1/', views.connect_sharepoint_step1, name='connect_sharepoint_step1'),
    path('customer/<slug:customer_slug>/connect/sharepoint/step2/', views.connect_sharepoint_step2, name='connect_sharepoint_step2'),
    path('customer/<slug:customer_slug>/connect/sharepoint/step3/', views.connect_sharepoint_step3, name='connect_sharepoint_step3'),
    
    # Migration operations
    path('customer/<slug:customer_slug>/index/', views.start_index, name='start_index'),
    path('customer/<slug:customer_slug>/create-tasks/', views.create_migration_tasks, name='create_migration_tasks'),
    path('customer/<slug:customer_slug>/migrate/', views.start_migration, name='start_migration'),
    path('customer/<slug:customer_slug>/retry/', views.retry_failed, name='retry_failed'),
]
