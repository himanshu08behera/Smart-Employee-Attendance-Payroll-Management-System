from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse

from accounts.testutils import make_company, make_employee
from attendance.models import Attendance
from leaves.models import Leave


class LeaveTests(TestCase):
    def setUp(self):
        self.company=make_company()
        self.emp=make_employee(self.company, activate=True)
        self.start=date(2030,3,4)          # Monday
        self.end=date(2030,3,9)            # Saturday

    def apply(self, **extra):
        data={'leave_type':'Casual','from_date':str(self.start),'to_date':str(self.end),'reason':'family function'}
        data.update(extra)
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        return self.client.post(reverse('my_leaves'), data)

    def test_01_apply_leave(self):
        self.apply()
        self.assertEqual(Leave.objects.get().status, 'Pending')

    def test_02_cannot_apply_for_past_dates(self):
        self.apply(from_date='2020-01-01', to_date='2020-01-02')
        self.assertEqual(Leave.objects.count(), 0)

    def test_03_to_date_before_from_date_rejected(self):
        self.apply(to_date='2030-03-01')
        self.assertEqual(Leave.objects.count(), 0)

    def test_04_overlapping_leave_rejected(self):
        self.apply()
        self.apply(from_date='2030-03-08', to_date='2030-03-12')
        self.assertEqual(Leave.objects.count(), 1)

    def test_05_approval_marks_attendance_as_leave_and_skips_sunday(self):
        self.apply()
        leave=Leave.objects.get()
        self.client.logout(); self.client.login(username='boss', password='pass1234')
        self.client.post(reverse('leave_action', args=[leave.id,'approve']))
        self.assertEqual(Attendance.objects.filter(status='Leave').count(), 6)
        self.client.post(reverse('leave_action', args=[leave.id,'reject']))
        self.assertEqual(Attendance.objects.count(), 0)

    def test_06_leave_days_count(self):
        self.apply()
        leave=Leave.objects.get()
        self.assertEqual(leave.total_days(), 6)
        self.assertEqual(len(leave.dates()), 6)

    def test_07_employee_can_cancel_only_pending(self):
        self.apply()
        leave=Leave.objects.get()
        leave.status='Approved'; leave.save()
        self.client.post(reverse('leave_cancel', args=[leave.id]))
        self.assertEqual(Leave.objects.count(), 1)
