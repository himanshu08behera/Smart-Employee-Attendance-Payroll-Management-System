import calendar
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, Sum

# Create your views here.
from accounts.decorators import company_required, employee_required
from accounts.utils import get_role
from employees.models import Employee
from payroll.models import SalarySlip
from payroll.utils import calculate_salary, predict_salary, monthly_report_rows, build_slip_pdf, money


def read_month_year(request):
    today=date.today()
    try:
        month=int(request.GET.get('month', today.month))
        year=int(request.GET.get('year', today.year))
        date(year, month, 1)
    except ValueError:
        month, year=today.month, today.year
    return month, year


def to_decimal(value):
    try:
        return Decimal(value or 0)
    except InvalidOperation:
        return None


# ==================== COMPANY SIDE ====================
@company_required
def slip_list(request):
    month, year=read_month_year(request)
    q=request.GET.get('q','').strip()
    show_all=request.GET.get('all')
    slips=SalarySlip.objects.filter(employee__company=request.company).select_related('employee','employee__dname')
    if not show_all:
        slips=slips.filter(month=month, year=year)
    if q:
        slips=slips.filter(Q(employee__name__icontains=q)|Q(employee__empid__icontains=q))
    total=slips.aggregate(t=Sum('net_salary'))['t'] or 0
    d={'slips':slips,'month':month,'year':year,'q':q,'show_all':show_all,'total':total,
       'months':[(i,calendar.month_name[i]) for i in range(1,13)],'years':range(date.today().year-2, date.today().year+1)}
    return render(request,'payroll/slip_list.html',d)


@company_required
def generate_slip(request):
    emps=Employee.objects.filter(company=request.company, is_active=True)
    today=date.today()
    if request.method=='POST':
        try:
            month=int(request.POST.get('month'))
            year=int(request.POST.get('year'))
            date(year, month, 1)
        except (TypeError, ValueError):
            messages.error(request,'Select a valid month and year.')
            return redirect('generate_slip')
        allow=to_decimal(request.POST.get('allowances'))
        deduct=to_decimal(request.POST.get('deductions'))
        if allow is None or deduct is None or allow<0 or deduct<0:
            messages.error(request,'Allowances and deductions must be valid numbers.')
            return redirect('generate_slip')
        if date(year, month, 1)>today.replace(day=1):
            messages.error(request,'You cannot generate slip for a future month.')
            return redirect('generate_slip')

        which=request.POST.get('employee','all')
        targets=emps if which=='all' else emps.filter(pk=which)
        count=0
        for e in targets:
            if e.joining_date>date(year, month, calendar.monthrange(year, month)[1]):
                continue          # joined after this month
            old=SalarySlip.objects.filter(employee=e, month=month, year=year).first()
            # for "all employees" we keep old allowances / deductions if the slip already exists
            if which=='all' and old:
                a, dd=old.allowances, old.deductions
            else:
                a, dd=allow, deduct
            s=calculate_salary(e, month, year, a, dd)
            s.pop('unpaid_leave')
            SalarySlip.objects.update_or_create(employee=e, month=month, year=year, defaults=s)
            count+=1
        messages.success(request,f'{count} salary slip(s) generated for {calendar.month_name[month]} {year}.')
        return redirect(f'/company/payroll/?month={month}&year={year}')
    d={'emps':emps,'month':today.month,'year':today.year,'months':[(i,calendar.month_name[i]) for i in range(1,13)],
       'years':range(today.year-2, today.year+1)}
    return render(request,'payroll/generate_slip.html',d)


@company_required
def slip_edit(request, id):
    slip=get_object_or_404(SalarySlip, pk=id, employee__company=request.company)
    if request.method=='POST':
        allow=to_decimal(request.POST.get('allowances'))
        deduct=to_decimal(request.POST.get('deductions'))
        if allow is None or deduct is None or allow<0 or deduct<0:
            messages.error(request,'Enter valid numbers.')
        else:
            slip.allowances=money(allow)
            slip.deductions=money(deduct)
            slip.net_salary=max(money(slip.per_day*slip.paid_days)+slip.allowances-slip.deductions, Decimal('0.00'))
            slip.save()
            messages.success(request,'Slip updated.')
            return redirect('slip_view', id=slip.id)
    return render(request,'payroll/slip_edit.html',{'slip':slip})


@company_required
def slip_delete(request, id):
    slip=get_object_or_404(SalarySlip, pk=id, employee__company=request.company)
    if request.method=='POST':
        slip.delete()
        messages.success(request,'Slip deleted.')
    return redirect('slip_list')


@company_required
def monthly_report(request):
    month, year=read_month_year(request)
    rows=monthly_report_rows(request.company, month, year)
    d={'rows':rows,'month':month,'year':year,'month_name':calendar.month_name[month],
       'total':sum(r['s']['net_salary'] for r in rows),
       'months':[(i,calendar.month_name[i]) for i in range(1,13)],'years':range(date.today().year-2, date.today().year+1)}
    return render(request,'payroll/monthly_report.html',d)


@company_required
def report_csv(request):
    month, year=read_month_year(request)
    rows=monthly_report_rows(request.company, month, year)
    response=HttpResponse(content_type='text/csv')
    response['Content-Disposition']=f'attachment; filename="attendance_payroll_{year}_{month:02d}.csv"'
    w=csv.writer(response)
    w.writerow(['Emp ID','Name','Department','Working Days','Present','Half Day','Paid Leave','Absent',
                'Late Days','Total Hours','Paid Days','Monthly Salary','Net Salary'])
    for r in rows:
        s=r['s']
        w.writerow([r['e'].empid, r['e'].name, r['e'].dname.dname, s['working_days'], s['present_days'],
                    s['half_days'], s['leave_days'], s['absent_days'], r['late'], r['hours'],
                    s['paid_days'], s['basic'], s['net_salary']])
    return response


@company_required
def salary_prediction(request):
    rows=[]
    for e in Employee.objects.filter(company=request.company, is_active=True).select_related('dname'):
        rows.append({'e':e,'p':predict_salary(e)})
    return render(request,'payroll/salary_prediction.html',{'rows':rows,'today':date.today()})


# ==================== SLIP VIEW (both sides) ====================
def get_slip_for_user(request, id):
    # company can open slips of its own employees, employee can open only his own slip
    slip=get_object_or_404(SalarySlip.objects.select_related('employee','employee__company','employee__dname'), pk=id)
    role, obj=get_role(request.user)
    if role=='company' and slip.employee.company_id==obj.id:
        return slip
    if role=='employee' and slip.employee_id==obj.id:
        return slip
    raise Http404('Slip not found')


def slip_view(request, id):
    slip=get_slip_for_user(request, id)
    return render(request,'payroll/slip_view.html',{'slip':slip,'month_name':calendar.month_name[slip.month]})


def slip_pdf(request, id):
    slip=get_slip_for_user(request, id)
    response=HttpResponse(build_slip_pdf(slip), content_type='application/pdf')
    response['Content-Disposition']=f'attachment; filename="salary_slip_{slip.employee.empid}_{slip.year}_{slip.month:02d}.pdf"'
    return response


# ==================== EMPLOYEE SIDE ====================
@employee_required
def my_slips(request):
    slips=SalarySlip.objects.filter(employee=request.employee)
    return render(request,'payroll/my_slips.html',{'slips':slips,'p':predict_salary(request.employee)})
