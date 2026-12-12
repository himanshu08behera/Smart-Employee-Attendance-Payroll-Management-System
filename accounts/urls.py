from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('company/register/', views.company_register, name='company_register'),
    path('company/login/', views.company_login, name='company_login'),
    path('company/settings/', views.company_settings, name='company_settings'),
    path('employee/activate/', views.employee_activate, name='employee_activate'),
    path('employee/login/', views.employee_login, name='employee_login'),
    path('employee/profile/', views.employee_profile, name='employee_profile'),
    path('password/change/', views.change_password, name='change_password'),
    path('logout/', views.user_logout, name='user_logout'),
]
