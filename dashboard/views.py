import calendar
from datetime import date, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum

# Create your views here.
from accounts.decorators import company_required, employee_required
from employees.models import Employee
from attendance.models import Attendance
from leaves.models import Leave
from payroll.models import SalarySlip
from payroll.utils import predict_salary
from dashboard.models import Announcement


def lakh(amount):
    # 83000 -> 0.83L
    amount=float(amount or 0)
    if amount>=100000:
        return f'{amount/100000:.2f}L'
    return f'{amount:,.0f}'


@company_required
def company_dashboard(request):
    company=request.company
    today=date.today()
    emps=Employee.objects.filter(company=company, is_active=True)
    total=emps.count()
    todays=Attendance.objects.filter(employee__company=company, date=today)
    came=todays.filter(check_in__isnull=False).count()

    # last 7 days chart
    week=[]
    for i in range(6,-1,-1):
        day=today-timedelta(days=i)
        cnt=Attendance.objects.filter(employee__company=company, date=day, check_in__isnull=False).count()
        week.append({'label':day.strftime('%a'),'count':cnt,'percent':int(cnt*100/total) if total else 0})

    # payroll card: this month's slips, if not generated yet then show the latest month that has slips
    slips_all=SalarySlip.objects.filter(employee__company=company)
    pay_month, pay_year=today.month, today.year
    if not slips_all.filter(month=pay_month, year=pay_year).exists():
        latest=slips_all.order_by('-year','-month').first()
        if latest:
            pay_month, pay_year=latest.month, latest.year
    paid=slips_all.filter(month=pay_month, year=pay_year).aggregate(t=Sum('net_salary'))['t']
    d={'total':total,
       'came':came,
       'percent':int(came*100/total) if total else 0,
       'inside':todays.filter(check_in__isnull=False, check_out__isnull=True).count(),
       'payroll':lakh(paid),
       'payroll_label':'Payroll This Month' if (pay_month, pay_year)==(today.month, today.year) else 'Payroll ('+calendar.month_abbr[pay_month]+' '+str(pay_year)+')',
       'slips':SalarySlip.objects.filter(employee__company=company).select_related('employee')[:5],
       'on_leave':Leave.objects.filter(employee__company=company, status='Approved',
                                       from_date__lte=today, to_date__gte=today).select_related('employee','employee__dname'),
       'pending_leaves':Leave.objects.filter(employee__company=company, status='Pending').count(),
       'week':week,'today':today,
       'announcements':Announcement.objects.filter(company=company)[:3]}
    return render(request,'dashboard/company_dashboard.html',d)


@employee_required
def employee_dashboard(request):
    emp=request.employee
    today=date.today()
    records=Attendance.objects.filter(employee=emp, date__year=today.year, date__month=today.month)
    d={'today':today,
       'att':Attendance.objects.filter(employee=emp, date=today).first(),
       'present':records.filter(status='Present').count(),
       'half':records.filter(status='Half Day').count(),
       'leave':records.filter(status='Leave').count(),
       'absent':records.filter(status='Absent').count(),
       'p':predict_salary(emp),
       'pending':Leave.objects.filter(employee=emp, status='Pending').count(),
       'slips':SalarySlip.objects.filter(employee=emp)[:3],
       'announcements':Announcement.objects.filter(company=emp.company)[:3],
       'month_name':calendar.month_name[today.month]}
    return render(request,'dashboard/employee_dashboard.html',d)


@company_required
def announcements(request):
    if request.method=='POST':
        title=request.POST.get('title','').strip()
        message=request.POST.get('message','').strip()
        if title and message:
            Announcement.objects.create(company=request.company, title=title, message=message)
            messages.success(request,'Announcement posted. All employees can see it.')
        else:
            messages.error(request,'Please enter title and message.')
        return redirect('announcements')
    return render(request,'dashboard/announcements.html',{'items':Announcement.objects.filter(company=request.company)})


@company_required
def announcement_delete(request, id):
    a=get_object_or_404(Announcement, pk=id, company=request.company)
    if request.method=='POST':
        a.delete()
        messages.success(request,'Announcement deleted.')
    return redirect('announcements')


@employee_required
def my_announcements(request):
    return render(request,'dashboard/announcements.html',{'items':Announcement.objects.filter(company=request.company)})
