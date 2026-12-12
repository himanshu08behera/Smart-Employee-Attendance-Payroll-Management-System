from datetime import date
from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, ProtectedError

# Create your views here.
from accounts.decorators import company_required
from employees.models import Department, Employee
from attendance.models import Attendance
from payroll.models import SalarySlip


def next_empid(company):
    # suggests EMP001, EMP002 ... which is not used
    n=Employee.objects.filter(company=company).count()+1
    while Employee.objects.filter(company=company, empid=f'EMP{n:03d}').exists():
        n+=1
    return f'EMP{n:03d}'


def read_form(request, company, e=None):
    # reads the employee form, returns (errors, data)
    errors=[]
    empid=request.POST.get('empid','').strip()
    name=request.POST.get('name','').strip()
    email=request.POST.get('email','').strip()
    dept=request.POST.get('dname','')
    job=request.POST.get('job','').strip()
    phone=request.POST.get('phone','').strip()
    salary=request.POST.get('salary','').strip()
    joining_date=request.POST.get('joining_date','')

    if not (empid and name and dept and job and phone and salary and joining_date):
        errors.append('Please fill all the required fields.')
    if not phone.isdigit() or len(phone)<10:
        errors.append('Phone number must have at least 10 digits.')
    try:
        salary=Decimal(salary)
        if salary<=0:
            errors.append('Salary must be more than 0.')
    except InvalidOperation:
        errors.append('Salary must be a number.')
    same=Employee.objects.filter(company=company, empid__iexact=empid)
    if e:
        same=same.exclude(pk=e.pk)
    if same.exists():
        errors.append('This Employee ID already exists in your company.')
    department=Department.objects.filter(company=company, pk=dept or 0).first()
    if department is None:
        errors.append('Please select a department.')
    data={'empid':empid,'name':name,'email':email,'dname':department,'job':job,'phone':phone,
          'salary':salary,'joining_date':joining_date,'is_active':request.POST.get('is_active','on')=='on'}
    return errors, data


@company_required
def employee_list(request):
    q=request.GET.get('q','').strip()
    dept=request.GET.get('dept','')
    status=request.GET.get('status','')

    emps=Employee.objects.filter(company=request.company).select_related('dname')
    if q:
        emps=emps.filter(Q(name__icontains=q)|Q(empid__icontains=q)|Q(job__icontains=q)|Q(phone__icontains=q)|Q(email__icontains=q))
    if dept:
        emps=emps.filter(dname_id=dept)
    if status=='active':
        emps=emps.filter(is_active=True)
    elif status=='inactive':
        emps=emps.filter(is_active=False)

    d={'emps':emps,'depts':Department.objects.filter(company=request.company),'q':q,'dept':dept,'status':status}
    if request.GET.get('partial'):
        return render(request,'employees/_rows.html',d)     # used by live search (JavaScript)
    return render(request,'employees/employee_list.html',d)


@company_required
def employee_add(request):
    depts=Department.objects.filter(company=request.company)
    if not depts.exists():
        messages.error(request,'Please add a department first.')
        return redirect('department_list')
    if request.method=='POST':
        errors, data=read_form(request, request.company)
        if errors:
            for er in errors:
                messages.error(request, er)
            return render(request,'employees/employee_form.html',{'depts':depts,'post':request.POST})
        e=Employee(company=request.company, **data)
        if request.FILES.get('profile_photo'):
            e.profile_photo=request.FILES['profile_photo']
        e.save()
        messages.success(request,f'{e.name} added. Employee can activate the account with company code {request.company.ccode} and Employee ID {e.empid}.')
        return redirect('employee_list')
    return render(request,'employees/employee_form.html',{'depts':depts,'empid':next_empid(request.company),'today':date.today()})


@company_required
def employee_edit(request, id):
    e=get_object_or_404(Employee, pk=id, company=request.company)
    depts=Department.objects.filter(company=request.company)
    if request.method=='POST':
        errors, data=read_form(request, request.company, e)
        if errors:
            for er in errors:
                messages.error(request, er)
            return render(request,'employees/employee_form.html',{'e':e,'depts':depts})
        for k, v in data.items():
            setattr(e, k, v)
        if request.FILES.get('profile_photo'):
            e.profile_photo=request.FILES['profile_photo']
        e.save()
        if e.user:                                  # keep login name in sync
            e.user.first_name=e.name
            e.user.email=e.email
            e.user.save()
        messages.success(request,'Employee updated.')
        return redirect('employee_detail', id=e.id)
    return render(request,'employees/employee_form.html',{'e':e,'depts':depts})


@company_required
def employee_detail(request, id):
    e=get_object_or_404(Employee, pk=id, company=request.company)
    today=date.today()
    try:
        year, month=[int(x) for x in request.GET.get('month', today.strftime('%Y-%m')).split('-')]
        date(year, month, 1)
    except ValueError:
        year, month=today.year, today.month
    records=Attendance.objects.filter(employee=e, date__year=year, date__month=month).order_by('-date')
    d={'e':e,'records':records,'month':f'{year}-{month:02d}',
       'present':records.filter(status='Present').count(),
       'half':records.filter(status='Half Day').count(),
       'leave':records.filter(status='Leave').count(),
       'absent':records.filter(status='Absent').count(),
       'slips':SalarySlip.objects.filter(employee=e)[:6]}
    return render(request,'employees/employee_detail.html',d)


@company_required
def employee_delete(request, id):
    e=get_object_or_404(Employee, pk=id, company=request.company)
    if request.method=='POST':
        name=e.name
        if e.user:
            e.user.delete()      # this also deletes the employee row (cascade)
        else:
            e.delete()
        messages.success(request,f'{name} deleted.')
        return redirect('employee_list')
    return render(request,'employees/employee_confirm_delete.html',{'e':e})


@company_required
def employee_reset_access(request, id):
    # if employee forgot password, company removes the login, employee activates again
    e=get_object_or_404(Employee, pk=id, company=request.company)
    if request.method=='POST' and e.user:
        e.user.delete()
        messages.success(request,'Login reset. Employee can activate the account again.')
    return redirect('employee_detail', id=id)


@company_required
def department_list(request):
    if request.method=='POST':
        dname=request.POST.get('dname','').strip()
        deptno=request.POST.get('deptno','').strip()
        if not dname or not deptno.isdigit():
            messages.error(request,'Enter department name and a numeric department number.')
        elif Department.objects.filter(company=request.company, deptno=deptno).exists():
            messages.error(request,'This department number already exists.')
        else:
            Department.objects.create(company=request.company, dname=dname, deptno=int(deptno))
            messages.success(request,'Department added.')
        return redirect('department_list')
    depts=Department.objects.filter(company=request.company)
    return render(request,'employees/department_list.html',{'depts':depts})


@company_required
def department_delete(request, id):
    dept=get_object_or_404(Department, pk=id, company=request.company)
    if request.method=='POST':
        try:
            dept.delete()
            messages.success(request,'Department deleted.')
        except ProtectedError:
            messages.error(request,'Employees are still in this department. Move or delete them first.')
    return redirect('department_list')
