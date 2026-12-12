from django.urls import path
from . import views

urlpatterns = [
    path('company/payroll/', views.slip_list, name='slip_list'),
    path('company/payroll/generate/', views.generate_slip, name='generate_slip'),
    path('company/payroll/report/', views.monthly_report, name='monthly_report'),
    path('company/payroll/report/csv/', views.report_csv, name='report_csv'),
    path('company/payroll/prediction/', views.salary_prediction, name='salary_prediction'),
    path('company/payroll/slip/<int:id>/edit/', views.slip_edit, name='slip_edit'),
    path('company/payroll/slip/<int:id>/delete/', views.slip_delete, name='slip_delete'),
    path('payroll/slip/<int:id>/', views.slip_view, name='slip_view'),
    path('payroll/slip/<int:id>/pdf/', views.slip_pdf, name='slip_pdf'),
    path('employee/slips/', views.my_slips, name='my_slips'),
]
