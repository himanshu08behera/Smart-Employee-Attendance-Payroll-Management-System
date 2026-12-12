from datetime import date, datetime
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.testutils import make_company, make_employee
from attendance.models import Attendance, DailyQR, ScanLog
from attendance.utils import get_today_qr, process_scan, QR_PREFIX
from leaves.models import Leave

DAY=date(2026,2,2)          # Monday


def at(hour, minute=0, second=0):
    return timezone.make_aware(datetime(2026,2,2,hour,minute,second))


class QRAttendanceTests(TestCase):
    def setUp(self):
        self.company=make_company()
        self.emp=make_employee(self.company)
        self.qr=get_today_qr(self.emp, today=DAY)

    def test_01_qr_is_same_for_whole_day(self):
        again=get_today_qr(self.emp, today=DAY)
        self.assertEqual(self.qr.token, again.token)
        self.assertEqual(DailyQR.objects.count(), 1)

    def test_02_qr_changes_every_day(self):
        tomorrow=get_today_qr(self.emp, today=date(2026,2,3))
        self.assertNotEqual(self.qr.token, tomorrow.token)

    def test_03_first_scan_is_check_in(self):
        ok, msg, data=process_scan(self.company, self.qr.token, now=at(9,10))
        self.assertTrue(ok)
        self.assertEqual(data['action'], 'Check In')
        att=Attendance.objects.get(employee=self.emp, date=DAY)
        self.assertEqual(att.check_in.strftime('%H:%M'), '09:10')
        self.assertEqual(att.status, 'Present')

    def test_04_qr_with_prefix_also_works(self):
        ok, msg, data=process_scan(self.company, QR_PREFIX+self.qr.token, now=at(9,10))
        self.assertTrue(ok)

    def test_05_full_day_checkout_is_present(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        ok, msg, data=process_scan(self.company, self.qr.token, now=at(17,30))
        self.assertTrue(ok)
        self.assertEqual(Attendance.objects.get().status, 'Present')

    def test_06_five_hours_is_half_day(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(14,0))
        self.assertEqual(Attendance.objects.get().status, 'Half Day')

    def test_07_one_hour_is_absent(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(10,0))
        self.assertEqual(Attendance.objects.get().status, 'Absent')

    def test_08_exactly_full_hours_is_present(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(17,0))      # exactly 8 hours
        self.assertEqual(Attendance.objects.get().status, 'Present')

    def test_09_exactly_half_hours_is_half_day(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(13,0))      # exactly 4 hours
        self.assertEqual(Attendance.objects.get().status, 'Half Day')

    def test_10_quick_second_scan_is_duplicate(self):
        process_scan(self.company, self.qr.token, now=at(9,0,0))
        ok, msg, data=process_scan(self.company, self.qr.token, now=at(9,0,20))
        self.assertFalse(ok)
        self.assertIsNone(Attendance.objects.get().check_out)

    def test_11_scan_after_checkout_is_rejected(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(18,0))
        ok, msg, data=process_scan(self.company, self.qr.token, now=at(18,30))
        self.assertFalse(ok)
        self.assertIn('already checked out', msg)

    def test_12_yesterdays_qr_is_expired(self):
        yesterday=get_today_qr(self.emp, today=date(2026,2,1))
        ok, msg, data=process_scan(self.company, yesterday.token, now=at(9,0))
        self.assertFalse(ok)
        self.assertIn('expired', msg)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_13_fake_token_is_rejected(self):
        ok, msg, data=process_scan(self.company, 'SAP|not-a-real-token', now=at(9,0))
        self.assertFalse(ok)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_14_empty_scan_is_rejected(self):
        self.assertFalse(process_scan(self.company, '', now=at(9,0))[0])

    def test_15_other_company_cannot_scan_this_qr(self):
        other=make_company(name='Other Co', username='boss2', ccode='CMP2222')
        ok, msg, data=process_scan(other, self.qr.token, now=at(9,0))
        self.assertFalse(ok)
        self.assertIn('does not belong', msg)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_16_inactive_employee_is_rejected(self):
        self.emp.is_active=False
        self.emp.save()
        self.assertFalse(process_scan(self.company, self.qr.token, now=at(9,0))[0])

    def test_17_employee_on_approved_leave_is_rejected(self):
        leave=Leave.objects.create(employee=self.emp, leave_type='Casual', from_date=DAY, to_date=DAY, reason='x', status='Approved')
        Attendance.objects.create(employee=self.emp, date=DAY, status='Leave', leave=leave)
        ok, msg, data=process_scan(self.company, self.qr.token, now=at(9,0))
        self.assertFalse(ok)
        self.assertIn('leave', msg)

    def test_18_late_check_in_is_flagged(self):
        process_scan(self.company, self.qr.token, now=at(10,30))      # shift 09:30 + 15 min grace
        self.assertTrue(Attendance.objects.get().is_late())

    def test_19_check_in_inside_grace_time_is_not_late(self):
        process_scan(self.company, self.qr.token, now=at(9,40))
        self.assertFalse(Attendance.objects.get().is_late())

    def test_20_absent_row_is_changed_to_present_when_employee_scans(self):
        Attendance.objects.create(employee=self.emp, date=DAY, status='Absent')
        ok, msg, data=process_scan(self.company, self.qr.token, now=at(9,0))
        self.assertTrue(ok)
        self.assertEqual(Attendance.objects.count(), 1)
        self.assertEqual(Attendance.objects.get().status, 'Present')

    def test_21_scan_log_keeps_movement(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(18,0))
        self.assertEqual(list(ScanLog.objects.order_by('id').values_list('action', flat=True)), ['Check In','Check Out'])

    def test_22_one_attendance_row_per_day(self):
        process_scan(self.company, self.qr.token, now=at(9,0))
        process_scan(self.company, self.qr.token, now=at(18,0))
        self.assertEqual(Attendance.objects.filter(employee=self.emp).count(), 1)


class ScannerViewTests(TestCase):
    def setUp(self):
        self.company=make_company()
        self.emp=make_employee(self.company, activate=True)

    def test_23_scan_api_works_for_company_and_blocks_employee(self):
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        qr_page=self.client.get(reverse('my_qr'))
        self.assertEqual(qr_page.status_code, 200)
        token=DailyQR.objects.get(employee=self.emp).token
        r=self.client.post(reverse('scan_api'), data='{"token":"%s"}' % token, content_type='application/json')
        self.assertEqual(r.status_code, 302)                       # employee cannot use the scanner
        self.assertEqual(Attendance.objects.count(), 0)
        self.client.logout()
        self.client.login(username='boss', password='pass1234')
        r=self.client.post(reverse('scan_api'), data='{"token":"%s"}' % token, content_type='application/json')
        self.assertTrue(r.json()['ok'])
        self.assertEqual(Attendance.objects.count(), 1)

    def test_24_qr_image_is_png_and_only_for_logged_in_employee(self):
        self.assertEqual(self.client.get(reverse('qr_image')).status_code, 302)
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        r=self.client.get(reverse('qr_image'))
        self.assertEqual(r['Content-Type'], 'image/png')
        self.assertTrue(r.content.startswith(b'\x89PNG'))

    def test_25_mark_absent_creates_rows_only_for_missing(self):
        make_employee(self.company, empid='EMP002', name='Second')
        Attendance.objects.create(employee=self.emp, date=date(2026,2,2), status='Present')
        self.client.login(username='boss', password='pass1234')
        self.client.post(reverse('mark_absent'), {'date':'2026-02-02'})
        self.assertEqual(Attendance.objects.filter(status='Absent').count(), 1)
        self.assertEqual(Attendance.objects.get(employee=self.emp).status, 'Present')

    def test_26_mark_absent_skips_sunday(self):
        self.client.login(username='boss', password='pass1234')
        self.client.post(reverse('mark_absent'), {'date':'2026-02-01'})
        self.assertEqual(Attendance.objects.count(), 0)
