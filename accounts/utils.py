import random
from .models import Company


def make_ccode():
    # company code like CMP4821, keep trying until it is unique
    while True:
        code='CMP'+str(random.randint(1000,9999))
        if not Company.objects.filter(ccode=code).exists():
            return code


def get_role(user):
    # tells us who is logged in: company owner or employee
    if not user.is_authenticated:
        return None, None
    company=Company.objects.filter(owner=user).first()
    if company:
        return 'company', company
    from employees.models import Employee
    emp=Employee.objects.filter(user=user).select_related('company','dname').first()
    if emp:
        return 'employee', emp
    return None, None
