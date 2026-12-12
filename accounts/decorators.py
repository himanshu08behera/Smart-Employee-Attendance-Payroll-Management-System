from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from .utils import get_role


def company_required(view_func):
    # only a logged in company owner can open the page
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        role, obj=get_role(request.user)
        if role!='company':
            messages.error(request,'Please login as Company to open that page.')
            return redirect('company_login')
        request.company=obj
        return view_func(request, *args, **kwargs)
    return wrapper


def employee_required(view_func):
    # only a logged in (and active) employee can open the page
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        role, obj=get_role(request.user)
        if role!='employee' or not obj.is_active:
            messages.error(request,'Please login as Employee to open that page.')
            return redirect('employee_login')
        request.employee=obj
        request.company=obj.company
        return view_func(request, *args, **kwargs)
    return wrapper
