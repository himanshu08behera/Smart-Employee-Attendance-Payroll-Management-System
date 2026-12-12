from django.urls import path
from . import views

urlpatterns = [
    path('employee/leaves/', views.my_leaves, name='my_leaves'),
    path('employee/leaves/<int:id>/cancel/', views.leave_cancel, name='leave_cancel'),
    path('company/leaves/', views.manage_leaves, name='manage_leaves'),
    path('company/leaves/<int:id>/<str:action>/', views.leave_action, name='leave_action'),
]
