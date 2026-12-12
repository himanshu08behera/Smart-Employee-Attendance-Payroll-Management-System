from datetime import date, datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

# Create your views here.
from accounts.decorators import company_required, employee_required
from leaves.models import Leave
from attendance.models import Attendance


# ---------------- employee side ----------------
@employee_required
def my_leaves(request):
    emp=request.employee
    if request.method=='POST':
        leave_type=request.POST.get('leave_type','')
        reason=request.POST.get('reason','').strip()
        try:
            from_date=datetime.strptime(request.POST.get('from_date',''),'%Y-%m-%d').date()
            to_date=datetime.strptime(request.POST.get('to_date',''),'%Y-%m-%d').date()
        except ValueError:
            messages.error(request,'Please select valid dates.')
            return redirect('my_leaves')

        overlap=Leave.objects.filter(employee=emp, status__in=['Pending','Approved'],
                                     from_date__lte=to_date, to_date__gte=from_date).exists()
        if leave_type not in dict(Leave.TYPES) or not reason:
            messages.error(request,'Please select leave type and write the reason.')
        elif to_date<from_date:
            messages.error(request,'To date cannot be before From date.')
        elif from_date<date.today():
            messages.error(request,'You cannot apply leave for past dates.')
        elif overlap:
            messages.error(request,'You already have a leave in these dates.')
        else:
            Leave.objects.create(employee=emp, leave_type=leave_type, from_date=from_date, to_date=to_date, reason=reason)
            messages.success(request,'Leave request sent to your company.')
        return redirect('my_leaves')
    leaves=Leave.objects.filter(employee=emp)
    return render(request,'leaves/my_leaves.html',{'leaves':leaves,'types':Leave.TYPES,'today':date.today()})


@employee_required
def leave_cancel(request, id):
    leave=get_object_or_404(Leave, pk=id, employee=request.employee)
    if request.method=='POST' and leave.status=='Pending':
        leave.delete()
        messages.success(request,'Leave request cancelled.')
    return redirect('my_leaves')


# ---------------- company side ----------------
@company_required
def manage_leaves(request):
    status=request.GET.get('status','Pending')
    leaves=Leave.objects.filter(employee__company=request.company).select_related('employee','employee__dname')
    if status in ('Pending','Approved','Rejected'):
        leaves=leaves.filter(status=status)
    return render(request,'leaves/manage_leaves.html',{'leaves':leaves,'status':status,'options':['Pending','Approved','Rejected','All']})


@company_required
def leave_action(request, id, action):
    leave=get_object_or_404(Leave, pk=id, employee__company=request.company)
    if request.method!='POST' or action not in ('approve','reject'):
        return redirect('manage_leaves')

    if action=='approve':
        leave.status='Approved'
        leave.save()
        # mark attendance as Leave for every day (not Sunday) of the leave
        for d in leave.dates():
            att=Attendance.objects.filter(employee=leave.employee, date=d).first()
            if att and att.check_in:
                continue                      # employee came to office that day, keep it
            Attendance.objects.update_or_create(employee=leave.employee, date=d,
                                                defaults={'status':'Leave','leave':leave})
        messages.success(request,'Leave approved and attendance marked as Leave.')
    else:
        leave.status='Rejected'
        leave.save()
        Attendance.objects.filter(leave=leave).delete()     # remove Leave rows if it was approved before
        messages.success(request,'Leave rejected.')
    return redirect('manage_leaves')
