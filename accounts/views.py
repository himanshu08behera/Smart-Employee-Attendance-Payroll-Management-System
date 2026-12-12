from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required

# Create your views here.
from accounts.models import Company
from accounts.utils import make_ccode, get_role
from accounts.decorators import company_required, employee_required
from employees.models import Employee


def home(request):
    # first page: user chooses Company or Employee
    role, obj=get_role(request.user)
    if role=='company':
        return redirect('company_dashboard')
    if role=='employee':
        return redirect('employee_dashboard')
    return render(request,'home.html')


def company_register(request):
    if request.method=='POST':
        cname=request.POST.get('cname','').strip()
        name=request.POST.get('name','').strip()
        email=request.POST.get('email','').strip()
        username=request.POST.get('username','').strip()
        password=request.POST.get('password','')
        cpassword=request.POST.get('cpassword','')

        if not (cname and name and username and password):
            messages.error(request,'Please fill all the required fields.')
        elif '_' in username:
            messages.error(request,'Username should not contain underscore (_).')
        elif User.objects.filter(username=username).exists():
            messages.error(request,'This username is already taken.')
        elif password!=cpassword:
            messages.error(request,'Both passwords must be same.')
        elif len(password)<6:
            messages.error(request,'Password must be at least 6 characters.')
        else:
            user=User.objects.create_user(username=username, password=password, email=email, first_name=name)
            Company.objects.create(owner=user, cname=cname, ccode=make_ccode())
            messages.success(request,'Company registered. Now login.')
            return redirect('company_login')
    return render(request,'accounts/company_register.html')


def company_login(request):
    if request.method=='POST':
        username=request.POST.get('username','').strip()
        password=request.POST.get('password','')
        user=authenticate(request, username=username, password=password)
        if user is None:
            messages.error(request,'Wrong username or password.')
        elif not Company.objects.filter(owner=user).exists():
            messages.error(request,'This account is not a company account. Use Employee login.')
        else:
            login(request, user)
            return redirect('company_dashboard')
    return render(request,'accounts/company_login.html')


def employee_activate(request):
    # employee can activate only if the company has already added him/her
    # and the company code, employee id and phone number all match
    if request.method=='POST':
        ccode=request.POST.get('ccode','').strip().upper()
        empid=request.POST.get('empid','').strip()
        phone=request.POST.get('phone','').strip()
        password=request.POST.get('password','')
        cpassword=request.POST.get('cpassword','')

        company=Company.objects.filter(ccode=ccode).first()
        emp=None
        if company:
            emp=Employee.objects.filter(company=company, empid__iexact=empid).first()

        if emp is None or emp.phone[-10:]!=phone[-10:] or len(phone)<10:
            messages.error(request,'Details do not match with company records. Please contact your company HR.')
        elif not emp.is_active:
            messages.error(request,'Your employee account is inactive. Contact HR.')
        elif emp.user is not None:
            messages.error(request,'Account is already activated. Please login.')
        elif password!=cpassword:
            messages.error(request,'Both passwords must be same.')
        elif len(password)<6:
            messages.error(request,'Password must be at least 6 characters.')
        else:
            username=f'{company.ccode}_{emp.empid}'
            user=User.objects.create_user(username=username, password=password, first_name=emp.name, email=emp.email)
            emp.user=user
            emp.save()
            messages.success(request,'Account activated. Now login.')
            return redirect('employee_login')
    return render(request,'accounts/employee_activate.html')


def employee_login(request):
    if request.method=='POST':
        ccode=request.POST.get('ccode','').strip().upper()
        empid=request.POST.get('empid','').strip()
        password=request.POST.get('password','')
        company=Company.objects.filter(ccode=ccode).first()
        emp=None
        if company:
            emp=Employee.objects.filter(company=company, empid__iexact=empid).first()
        user=None
        if emp and emp.user:
            user=authenticate(request, username=emp.user.username, password=password)
        if user is None:
            messages.error(request,'Wrong company code, employee id or password.')
        elif not emp.is_active:
            messages.error(request,'Your employee account is inactive. Contact HR.')
        else:
            login(request, user)
            return redirect('employee_dashboard')
    return render(request,'accounts/employee_login.html')


def user_logout(request):
    logout(request)
    messages.success(request,'Logged out successfully.')
    return redirect('home')


@company_required
def company_settings(request):
    company=request.company
    if request.method=='POST':
        try:
            company.cname=request.POST.get('cname','').strip() or company.cname
            company.shift_start=request.POST.get('shift_start')
            company.grace_minutes=int(request.POST.get('grace_minutes',15))
            company.full_hours=float(request.POST.get('full_hours',8))
            company.half_hours=float(request.POST.get('half_hours',4))
            if company.half_hours>=company.full_hours:
                raise ValueError('half')
            company.save()
            company.refresh_from_db()
            messages.success(request,'Settings saved.')
            return redirect('company_settings')
        except ValueError:
            messages.error(request,'Please enter valid values (half day hours must be less than full day hours).')
    return render(request,'accounts/company_settings.html',{'c':company})


@login_required
def change_password(request):
    if request.method=='POST':
        old=request.POST.get('old','')
        new=request.POST.get('new','')
        confirm=request.POST.get('confirm','')
        if not request.user.check_password(old):
            messages.error(request,'Old password is wrong.')
        elif new!=confirm:
            messages.error(request,'New passwords must be same.')
        elif len(new)<6:
            messages.error(request,'Password must be at least 6 characters.')
        else:
            request.user.set_password(new)
            request.user.save()
            update_session_auth_hash(request, request.user)   # keeps the user logged in
            messages.success(request,'Password changed successfully.')
            return redirect('change_password')
    return render(request,'accounts/change_password.html')


@employee_required
def employee_profile(request):
    return render(request,'accounts/employee_profile.html',{'e':request.employee})
