import io
import secrets
from datetime import datetime
from decimal import Decimal

import qrcode
from django.conf import settings
from django.utils import timezone

from attendance.models import Attendance, DailyQR, ScanLog

QR_PREFIX='SAP|'     # every QR of this project starts with this


def get_today_qr(employee, today=None):
    # one QR per employee per day (created when employee opens the QR page first time)
    today=today or timezone.localdate()
    qr, created=DailyQR.objects.get_or_create(employee=employee, qr_date=today,
                                              defaults={'token':secrets.token_urlsafe(24)})
    return qr


def make_qr_png(text):
    img=qrcode.make(text, box_size=10, border=2)
    buf=io.BytesIO()
    img.save(buf)
    return buf.getvalue()


def process_scan(company, raw, now=None):
    """
    Called when the company scanner reads a QR code.
    Returns (ok, message, data)
    first scan of the day = check in, second scan = check out
    """
    now=timezone.localtime(now) if now else timezone.localtime()
    today=now.date()
    token=(raw or '').strip()
    if token.startswith(QR_PREFIX):
        token=token[len(QR_PREFIX):]

    qr=DailyQR.objects.filter(token=token).select_related('employee','employee__dname','employee__company').first() if token else None
    if qr is None:
        return False, 'Invalid QR code.', None
    emp=qr.employee
    if emp.company_id!=company.id:
        return False, 'This QR does not belong to your company.', None
    if qr.qr_date!=today:
        return False, 'This QR code is expired. It was valid only for '+qr.qr_date.strftime('%d %b %Y')+'.', None
    if not emp.is_active:
        return False, 'This employee is inactive.', None

    att=Attendance.objects.filter(employee=emp, date=today).first()
    if att and att.status=='Leave' and not att.check_in:
        return False, f'{emp.name} is on approved leave today.', None

    data={'name':emp.name,'empid':emp.empid,'dept':emp.dname.dname,'job':emp.job,
          'photo':emp.profile_photo.url if emp.profile_photo else ''}

    # ----- first scan = check in -----
    if att is None or att.check_in is None:
        if att is None:
            att=Attendance(employee=emp, date=today)
        att.check_in=now.time().replace(microsecond=0)
        att.status='Present'
        att.save()
        ScanLog.objects.create(employee=emp, action='Check In', note='Late' if att.is_late() else '')
        data.update({'action':'Check In','time':att.check_in.strftime('%I:%M %p'),'late':att.is_late(),'status':att.status})
        return True, f'Welcome {emp.name}! Check-in marked.', data

    # ----- already checked out -----
    if att.check_out:
        ScanLog.objects.create(employee=emp, action='Duplicate', note='Already checked out')
        return False, f'{emp.name} has already checked out today.', None

    # ----- duplicate scan (scanned again within few seconds) -----
    seconds=(datetime.combine(today, now.time())-datetime.combine(today, att.check_in)).total_seconds()
    if seconds<settings.SCAN_COOLDOWN_SECONDS:
        ScanLog.objects.create(employee=emp, action='Duplicate', note='Scanned again too quickly')
        return False, f'{emp.name} was just scanned. Duplicate scan ignored.', None

    # ----- second scan = check out, now decide the status -----
    att.check_out=now.time().replace(microsecond=0)
    hours=Decimal(str(att.hours_worked()))
    if hours>=company.full_hours:
        att.status='Present'
    elif hours>=company.half_hours:
        att.status='Half Day'
    else:
        att.status='Absent'
    att.save()
    ScanLog.objects.create(employee=emp, action='Check Out', note=f'{hours} hours')
    data.update({'action':'Check Out','time':att.check_out.strftime('%I:%M %p'),'hours':float(hours),'status':att.status})
    return True, f'Goodbye {emp.name}! Check-out marked ({att.status}).', data
