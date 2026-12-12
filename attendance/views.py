import json
from datetime import date, datetime
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.views.decorators.http import require_POST

# Create your views here.
from accounts.decorators import company_required, employee_required
from employees.models import Employee
from attendance.models import Attendance, ScanLog
from attendance.utils import get_today_qr, make_qr_png, process_scan, QR_PREFIX


def read_date(value, default=None):
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return default or date.today()


# ==================== COMPANY SIDE ====================
@company_required
def attendance_list(request):
    # attendance of all employees for one date
    day=read_date(request.GET.get('date'))
    q=request.GET.get('q','').strip()
    status=request.GET.get('status','')

    emps=Employee.objects.filter(company=request.company, is_active=True).select_related('dname')
    if q:
        emps=emps.filter(Q(name__icontains=q)|Q(empid__icontains=q))
    records={a.employee_id:a for a in Attendance.objects.filter(employee__company=request.company, date=day)}

    rows=[]
    for e in emps:
        a=records.get(e.id)
        label=a.status if a else 'Not Marked'
        if status and status!=label:
            continue
        rows.append({'e':e,'a':a,'label':label})

    all_records=records.values()
    d={'rows':rows,'day':day,'q':q,'status':status,
       'present':sum(1 for a in all_records if a.status=='Present'),
       'half':sum(1 for a in all_records if a.status=='Half Day'),
       'leave':sum(1 for a in all_records if a.status=='Leave'),
       'absent':sum(1 for a in all_records if a.status=='Absent'),
       'statuses':['Present','Half Day','Leave','Absent','Not Marked']}
    if request.GET.get('partial'):
        return render(request,'attendance/_rows.html',d)
    return render(request,'attendance/attendance_list.html',d)


@company_required
def attendance_history(request):
    # look up attendance history of one employee between two dates
    emps=Employee.objects.filter(company=request.company).order_by('name')
    empid=request.GET.get('employee','')
    from_date=read_date(request.GET.get('from'), date.today().replace(day=1))
    to_date=read_date(request.GET.get('to'))
    status=request.GET.get('status','')
    records=None
    if empid:
        records=Attendance.objects.filter(employee__company=request.company, employee_id=empid,
                                          date__range=(from_date,to_date)).select_related('employee')
        if status:
            records=records.filter(status=status)
    d={'emps':emps,'empid':empid,'from_date':from_date,'to_date':to_date,'status':status,'records':records,
       'statuses':['Present','Half Day','Leave','Absent']}
    return render(request,'attendance/attendance_history.html',d)


@company_required
def attendance_mark(request):
    # company can mark / correct attendance by hand
    emps=Employee.objects.filter(company=request.company, is_active=True)
    if request.method=='POST':
        e=get_object_or_404(Employee, pk=request.POST.get('employee'), company=request.company)
        day=read_date(request.POST.get('date'))
        status=request.POST.get('status')
        check_in=request.POST.get('check_in') or None
        check_out=request.POST.get('check_out') or None
        if status not in dict(Attendance.STATUS):
            messages.error(request,'Select a valid status.')
        elif day>date.today():
            messages.error(request,'You cannot mark attendance for a future date.')
        else:
            Attendance.objects.update_or_create(employee=e, date=day,
                defaults={'status':status,'check_in':check_in,'check_out':check_out,
                          'remarks':request.POST.get('remarks','').strip()})
            messages.success(request,f'Attendance saved for {e.name} on {day}.')
            return redirect(f"/company/attendance/?date={day}")
    d={'emps':emps,'sel':request.GET.get('employee',''),'day':read_date(request.GET.get('date')),
       'statuses':Attendance.STATUS}
    rec=Attendance.objects.filter(employee_id=d['sel'] or 0, employee__company=request.company, date=d['day']).first()
    d['rec']=rec
    return render(request,'attendance/attendance_mark.html',d)


@company_required
@require_POST
def mark_absent(request):
    # employees who have no record for the date are marked Absent
    day=read_date(request.POST.get('date'))
    if day>date.today():
        messages.error(request,'You cannot mark absent for a future date.')
    elif day.weekday()==6:
        messages.error(request,'Sunday is a weekly off.')
    else:
        count=0
        for e in Employee.objects.filter(company=request.company, is_active=True, joining_date__lte=day):
            obj, created=Attendance.objects.get_or_create(employee=e, date=day, defaults={'status':'Absent'})
            if created:
                count+=1
        messages.success(request,f'{count} employee(s) marked Absent for {day}.')
    return redirect(f"/company/attendance/?date={day}")


@company_required
def movements(request):
    # who came, when they came and when they left
    day=read_date(request.GET.get('date'))
    q=request.GET.get('q','').strip()
    logs=ScanLog.objects.filter(employee__company=request.company, scanned_at__date=day).select_related('employee','employee__dname')
    if q:
        logs=logs.filter(Q(employee__name__icontains=q)|Q(employee__empid__icontains=q))
    inside=Attendance.objects.filter(employee__company=request.company, date=date.today(),
                                     check_in__isnull=False, check_out__isnull=True).select_related('employee')
    return render(request,'attendance/movements.html',{'logs':logs,'day':day,'q':q,'inside':inside})


@company_required
def scanner(request):
    recent=ScanLog.objects.filter(employee__company=request.company, scanned_at__date=date.today()).select_related('employee')[:8]
    return render(request,'attendance/scanner.html',{'recent':recent})


@company_required
@require_POST
def scan_api(request):
    # the scanner page (JavaScript) sends the scanned text here
    try:
        raw=json.loads(request.body).get('token','')
    except (ValueError, AttributeError):
        raw=''
    ok, message, data=process_scan(request.company, raw)
    return JsonResponse({'ok':ok,'message':message,'data':data})


# ==================== EMPLOYEE SIDE ====================
@employee_required
def my_qr(request):
    qr=get_today_qr(request.employee)
    today_att=Attendance.objects.filter(employee=request.employee, date=date.today()).first()
    return render(request,'attendance/my_qr.html',{'qr':qr,'att':today_att,'today':date.today()})


@employee_required
def qr_image(request):
    # the image is made only for the logged in employee, so nobody can open other employee's QR
    qr=get_today_qr(request.employee)
    response=HttpResponse(make_qr_png(QR_PREFIX+qr.token), content_type='image/png')
    response['Cache-Control']='no-store'
    return response


@employee_required
def my_attendance(request):
    today=date.today()
    try:
        year, month=[int(x) for x in request.GET.get('month', today.strftime('%Y-%m')).split('-')]
        date(year, month, 1)
    except ValueError:
        year, month=today.year, today.month
    # only the logged in employee's records
    records=Attendance.objects.filter(employee=request.employee, date__year=year, date__month=month)
    d={'records':records,'month':f'{year}-{month:02d}',
       'present':records.filter(status='Present').count(),
       'half':records.filter(status='Half Day').count(),
       'leave':records.filter(status='Leave').count(),
       'absent':records.filter(status='Absent').count()}
    return render(request,'attendance/my_attendance.html',d)
