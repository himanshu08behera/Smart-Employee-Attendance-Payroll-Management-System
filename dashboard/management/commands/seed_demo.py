import random
from datetime import date, time, timedelta, datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

from accounts.models import Company
from employees.models import Department, Employee
from attendance.models import Attendance
from leaves.models import Leave
from payroll.models import SalarySlip
from payroll.utils import calculate_salary
from dashboard.models import Announcement


class Command(BaseCommand):
    help='Creates a demo company with employees, attendance, leaves and salary slips'

    def handle(self, *args, **kwargs):
        if User.objects.filter(username='democompany').exists():
            self.stdout.write('Demo data already exists. Delete db.sqlite3 and run migrate again to reset.')
            return
        random.seed(7)
        today=date.today()

        user=User.objects.create_user(username='democompany', password='Demo@123', first_name='Demo Admin')
        company=Company.objects.create(owner=user, cname='Demo Tech Pvt Ltd', ccode='CMP1001')

        depts={}
        for no, name in [(1,'Sales'),(2,'IT'),(3,'HR'),(4,'Finance')]:
            depts[name]=Department.objects.create(company=company, deptno=no, dname=name)

        people=[('EMP001','Pooja Kumari','IT','Python Developer',52000),
                ('EMP002','Sumit Kumar','Sales','Sales Executive',30000),
                ('EMP003','Sohan Kumar','HR','HR Executive',38000),
                ('EMP004','Mohan Kumar','Finance','Accountant',45000),
                ('EMP005','Anjali Singh','IT','QA Engineer',40000),
                ('EMP006','Rahul Verma','Sales','Sales Manager',60000)]
        emps=[]
        for i, (empid, name, dept, job, salary) in enumerate(people):
            e=Employee.objects.create(company=company, empid=empid, name=name, dname=depts[dept], job=job,
                                      phone=f'98765000{i+1:02d}', salary=salary, email=name.split()[0].lower()+'@demo.com',
                                      joining_date=today-timedelta(days=200))
            u=User.objects.create_user(username=f'CMP1001_{empid}', password='Emp@1234', first_name=name)
            e.user=u
            e.save()
            emps.append(e)

        # attendance of last month and this month (till yesterday)
        first_this=today.replace(day=1)
        start=(first_this-timedelta(days=1)).replace(day=1)
        d=start
        while d<today:
            if d.weekday()!=6:
                for e in emps:
                    r=random.random()
                    if r<0.80:
                        status='Present'; cin=time(9, random.randint(0,50)); cout=time(18, random.randint(0,30))
                    elif r<0.88:
                        status='Half Day'; cin=time(9, random.randint(0,30)); cout=time(13, random.randint(30,59))
                    elif r<0.94:
                        status='Leave'; cin=cout=None
                    else:
                        status='Absent'; cin=cout=None
                    Attendance.objects.create(employee=e, date=d, status=status, check_in=cin, check_out=cout)
            d+=timedelta(days=1)

        # today: three employees have already checked in (nobody checked out yet)
        if today.weekday()!=6:
            for e in emps[2:5]:
                Attendance.objects.update_or_create(employee=e, date=today, defaults={'status':'Present','check_in':time(9, random.randint(0,25))})

        # leaves: two employees on leave today (like the dashboard screenshot) and one pending request
        for e in emps[:2]:
            lv=Leave.objects.create(employee=e, leave_type='Casual', from_date=today, to_date=today, reason='Personal work', status='Approved')
            if today.weekday()!=6:
                Attendance.objects.update_or_create(employee=e, date=today, defaults={'status':'Leave','leave':lv,'check_in':None,'check_out':None})
        Leave.objects.create(employee=emps[3], leave_type='Sick', from_date=today+timedelta(days=3), to_date=today+timedelta(days=4), reason='Fever and rest')

        # salary slips for last month
        last=first_this-timedelta(days=1)
        for e in emps:
            s=calculate_salary(e, last.month, last.year, allowances=1500, deductions=500)
            s.pop('unpaid_leave')
            SalarySlip.objects.create(employee=e, month=last.month, year=last.year, **s)

        Announcement.objects.create(company=company, title='Welcome to PayrollPro', message='From now attendance is marked by scanning your daily QR code at the office entrance.')
        Announcement.objects.create(company=company, title='Holiday notice', message='Office will remain closed on the last Saturday of this month.')

        self.stdout.write(self.style.SUCCESS('Demo data created.'))
        self.stdout.write('Company login  : username democompany / password Demo@123')
        self.stdout.write('Employee login : company code CMP1001, Employee ID EMP001 / password Emp@1234')
