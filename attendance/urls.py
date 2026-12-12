from django.urls import path
from . import views

urlpatterns = [
    # company side
    path('company/attendance/', views.attendance_list, name='attendance_list'),
    path('company/attendance/history/', views.attendance_history, name='attendance_history'),
    path('company/attendance/mark/', views.attendance_mark, name='attendance_mark'),
    path('company/attendance/mark-absent/', views.mark_absent, name='mark_absent'),
    path('company/movements/', views.movements, name='movements'),
    path('company/scanner/', views.scanner, name='scanner'),
    path('company/scanner/api/', views.scan_api, name='scan_api'),
    # employee side
    path('employee/qr/', views.my_qr, name='my_qr'),
    path('employee/qr.png', views.qr_image, name='qr_image'),
    path('employee/attendance/', views.my_attendance, name='my_attendance'),
]
