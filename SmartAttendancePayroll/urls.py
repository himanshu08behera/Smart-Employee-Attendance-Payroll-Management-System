"""
URL configuration for SmartAttendancePayroll project.
Every app has its own urls.py and we include them here.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('', include('dashboard.urls')),
    path('', include('employees.urls')),
    path('', include('attendance.urls')),
    path('', include('leaves.urls')),
    path('', include('payroll.urls')),
]+static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
