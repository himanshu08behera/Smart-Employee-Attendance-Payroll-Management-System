from django.urls import path
from . import views

urlpatterns = [
    path('company/employees/', views.employee_list, name='employee_list'),
    path('company/employees/add/', views.employee_add, name='employee_add'),
    path('company/employees/<int:id>/', views.employee_detail, name='employee_detail'),
    path('company/employees/<int:id>/edit/', views.employee_edit, name='employee_edit'),
    path('company/employees/<int:id>/delete/', views.employee_delete, name='employee_delete'),
    path('company/employees/<int:id>/reset-access/', views.employee_reset_access, name='employee_reset_access'),
    path('company/departments/', views.department_list, name='department_list'),
    path('company/departments/<int:id>/delete/', views.department_delete, name='department_delete'),
]
