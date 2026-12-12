# small helper functions used only inside the test files
from datetime import date
from decimal import Decimal
from django.contrib.auth.models import User

from accounts.models import Company
from employees.models import Department, Employee
from attendance.models import Attendance


def make_company(name='Test Co', username='boss', ccode='CMP1111'):
    user=User.objects.create_user(username=username, password='pass1234', first_name='Boss')
    return Company.objects.create(owner=user, cname=name, ccode=ccode)


def make_employee(company, empid='EMP001', name='Ravi Kumar', salary=24000, joining=date(2025,1,1), phone='9876543210', activate=False):
    dept, _=Department.objects.get_or_create(company=company, deptno=1, defaults={'dname':'IT'})
    emp=Employee.objects.create(company=company, empid=empid, name=name, dname=dept, job='Developer',
                                phone=phone, salary=Decimal(salary), joining_date=joining)
    if activate:
        user=User.objects.create_user(username=f'{company.ccode}_{empid}', password='emp12345', first_name=name)
        emp.user=user
        emp.save()
    return emp


def mark(emp, year, month, days, status, leave=None):
    # marks the same status for many days of a month
    for d in days:
        Attendance.objects.create(employee=emp, date=date(year, month, d), status=status, leave=leave)
