from django.urls import path
from . import views

urlpatterns = [
    path('company/dashboard/', views.company_dashboard, name='company_dashboard'),
    path('employee/dashboard/', views.employee_dashboard, name='employee_dashboard'),
    path('company/announcements/', views.announcements, name='announcements'),
    path('company/announcements/<int:id>/delete/', views.announcement_delete, name='announcement_delete'),
    path('employee/announcements/', views.my_announcements, name='my_announcements'),
]
