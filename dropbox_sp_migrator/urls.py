"""URL configuration for dropbox_sp_migrator project."""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('migration/', include('migration.urls')),
]
