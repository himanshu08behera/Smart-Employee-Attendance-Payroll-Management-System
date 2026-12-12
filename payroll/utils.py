import calendar
import io
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from attendance.models import Attendance

TWO=Decimal('0.01')


def money(value):
    return Decimal(value).quantize(TWO, rounding=ROUND_HALF_UP)


def count_working_days(start, end):
    # number of days between start and end (both included) except Sundays
    count=0
    d=start
    while d<=end:
        if d.weekday()!=6:
            count+=1
        d+=timedelta(days=1)
    return count


def attendance_counts(employee, start, end):
    # reads attendance of the employee between two dates (Sundays are ignored)
    rows=Attendance.objects.filter(employee=employee, date__range=(start,end)).exclude(date__week_day=1)
    return {
        'present':rows.filter(status='Present').count(),
        'half':rows.filter(status='Half Day').count(),
        'paid_leave':rows.filter(status='Leave').exclude(leave__leave_type='Unpaid').count(),
        'unpaid_leave':rows.filter(status='Leave', leave__leave_type='Unpaid').count(),
    }


def calculate_salary(employee, month, year, allowances=0, deductions=0):
    """
    per day salary = monthly salary / working days of that month (Sundays are off)
    paid days      = present + (half days x 0.5) + paid leave
    net salary     = (per day salary x paid days) + allowances - deductions
    """
    first=date(year, month, 1)
    last=date(year, month, calendar.monthrange(year, month)[1])
    total_wd=count_working_days(first, last)
    per_day=money(Decimal(employee.salary)/total_wd)

    c=attendance_counts(employee, first, last)
    paid_days=Decimal(c['present'])+Decimal(c['half'])*Decimal('0.5')+Decimal(c['paid_leave'])
    if paid_days>total_wd:
        paid_days=Decimal(total_wd)

    # days before joining date are not counted as absent
    start=max(first, employee.joining_date)
    eligible=count_working_days(start, last) if start<=last else 0
    absent=max(eligible-c['present']-c['half']-c['paid_leave']-c['unpaid_leave'], 0)

    allowances=money(allowances or 0)
    deductions=money(deductions or 0)
    net=money(per_day*paid_days)+allowances-deductions
    if net<0:
        net=Decimal('0.00')
    return {'working_days':total_wd,'present_days':c['present'],'half_days':c['half'],
            'leave_days':c['paid_leave'],'unpaid_leave':c['unpaid_leave'],'absent_days':absent,
            'paid_days':paid_days,'basic':money(employee.salary),'per_day':per_day,
            'allowances':allowances,'deductions':deductions,'net_salary':net}


def predict_salary(employee, today=None):
    """
    Simple salary prediction for the running month.
    We see how many days the employee was paid till yesterday and
    assume the same attendance rate for the remaining days.
    """
    today=today or date.today()
    first=today.replace(day=1)
    last=date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])
    total_wd=count_working_days(first, last)
    per_day=money(Decimal(employee.salary)/total_wd)

    start=max(first, employee.joining_date)
    cutoff=today-timedelta(days=1)
    elapsed=count_working_days(start, cutoff) if start<=cutoff else 0
    c=attendance_counts(employee, start, cutoff) if elapsed else {'present':0,'half':0,'paid_leave':0,'unpaid_leave':0}
    paid_so_far=Decimal(c['present'])+Decimal(c['half'])*Decimal('0.5')+Decimal(c['paid_leave'])

    if elapsed==0:
        rate=Decimal(1)                 # month just started, assume full attendance
    else:
        rate=paid_so_far/elapsed
    expected_days=min(rate*total_wd, Decimal(total_wd))
    return {'elapsed':elapsed,'paid_so_far':paid_so_far,'rate':round(rate*100),
            'expected_days':expected_days.quantize(Decimal('0.1')),
            'expected_salary':money(per_day*expected_days),'total_wd':total_wd}


def monthly_report_rows(company, month, year):
    # one row for every employee, used in the monthly report page and CSV download
    from employees.models import Employee
    first=date(year, month, 1)
    last=date(year, month, calendar.monthrange(year, month)[1])
    rows=[]
    for e in Employee.objects.filter(company=company, is_active=True).select_related('dname'):
        if e.joining_date>last:
            continue
        s=calculate_salary(e, month, year)
        recs=Attendance.objects.filter(employee=e, date__range=(first,last))
        late=sum(1 for a in recs if a.is_late())
        hours=sum(a.hours_worked() or 0 for a in recs)
        rows.append({'e':e,'s':s,'late':late,'hours':round(hours,1)})
    return rows


def build_slip_pdf(slip):
    # makes the salary slip as a PDF (uses reportlab)
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    e=slip.employee
    styles=getSampleStyleSheet()
    buf=io.BytesIO()
    doc=SimpleDocTemplate(buf, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    items=[Paragraph(f'<b>{e.company.cname}</b>', styles['Title']),
           Paragraph(f'Salary Slip for {calendar.month_name[slip.month]} {slip.year}', styles['Heading3']),
           Spacer(1, 0.4*cm)]

    info=[['Employee Name', e.name, 'Employee ID', e.empid],
          ['Department', e.dname.dname, 'Designation', e.job],
          ['Joining Date', e.joining_date.strftime('%d %b %Y'), 'Working Days', str(slip.working_days)]]
    t=Table(info, colWidths=[3.5*cm, 5*cm, 3.5*cm, 5*cm])
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),
                           ('BACKGROUND',(0,0),(0,-1),colors.whitesmoke),
                           ('BACKGROUND',(2,0),(2,-1),colors.whitesmoke)]))
    items+=[t, Spacer(1, 0.5*cm)]

    att=[['Attendance','Days'],['Present',slip.present_days],['Half Day',slip.half_days],
         ['Paid Leave',slip.leave_days],['Absent',slip.absent_days],['Paid Days',slip.paid_days]]
    t2=Table(att, colWidths=[8*cm, 4*cm])
    t2.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),
                            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1e3a8a')),
                            ('TEXTCOLOR',(0,0),(-1,0),colors.white)]))
    items+=[t2, Spacer(1, 0.5*cm)]

    pay=[['Earnings','Amount (Rs.)'],
         ['Monthly Salary', f'{slip.basic}'],
         ['Per Day Salary', f'{slip.per_day}'],
         ['Allowances', f'{slip.allowances}'],
         ['Deductions', f'- {slip.deductions}'],
         ['NET SALARY', f'{slip.net_salary}']]
    t3=Table(pay, colWidths=[8*cm, 4*cm])
    t3.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),
                            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1e3a8a')),
                            ('TEXTCOLOR',(0,0),(-1,0),colors.white),
                            ('BACKGROUND',(0,-1),(-1,-1),colors.HexColor('#dcfce7')),
                            ('FONTNAME',(0,-1),(-1,-1),'Helvetica-Bold')]))
    items+=[t3, Spacer(1, 0.8*cm),
            Paragraph('This is a computer generated salary slip.', styles['Italic'])]
    doc.build(items)
    return buf.getvalue()
