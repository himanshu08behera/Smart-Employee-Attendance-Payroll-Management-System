from datetime import date, timedelta
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from accounts.models import Company
from accounts.testutils import make_company, make_employee
from employees.models import Employee
from leaves.models import Leave
from attendance.models import Attendance


class RegistrationLoginTests(TestCase):
    def test_01_company_register_and_login(self):
        r=self.client.post(reverse('company_register'), {'cname':'ABC Ltd','name':'Himanshu','username':'abc','password':'secret12','cpassword':'secret12'})
        self.assertRedirects(r, reverse('company_login'))
        company=Company.objects.get(cname='ABC Ltd')
        self.assertTrue(company.ccode.startswith('CMP'))
        r=self.client.post(reverse('company_login'), {'username':'abc','password':'secret12'})
        self.assertRedirects(r, reverse('company_dashboard'))

    def test_02_register_password_mismatch(self):
        self.client.post(reverse('company_register'), {'cname':'ABC Ltd','name':'H','username':'abc','password':'secret12','cpassword':'different'})
        self.assertEqual(Company.objects.count(), 0)

    def test_03_employee_can_activate_only_with_matching_details(self):
        company=make_company()
        emp=make_employee(company, phone='9876543210')
        bad_phone=self.client.post(reverse('employee_activate'), {'ccode':'CMP1111','empid':'EMP001','phone':'9000000000','password':'abc12345','cpassword':'abc12345'})
        emp.refresh_from_db(); self.assertIsNone(emp.user)
        bad_company=self.client.post(reverse('employee_activate'), {'ccode':'CMP9999','empid':'EMP001','phone':'9876543210','password':'abc12345','cpassword':'abc12345'})
        emp.refresh_from_db(); self.assertIsNone(emp.user)
        unknown=self.client.post(reverse('employee_activate'), {'ccode':'CMP1111','empid':'EMP777','phone':'9876543210','password':'abc12345','cpassword':'abc12345'})
        self.assertEqual(User.objects.filter(username__contains='_').count(), 0)
        ok=self.client.post(reverse('employee_activate'), {'ccode':'CMP1111','empid':'EMP001','phone':'9876543210','password':'abc12345','cpassword':'abc12345'})
        self.assertRedirects(ok, reverse('employee_login'))
        emp.refresh_from_db(); self.assertIsNotNone(emp.user)

    def test_04_employee_cannot_activate_twice(self):
        company=make_company()
        make_employee(company, activate=True)
        self.client.post(reverse('employee_activate'), {'ccode':'CMP1111','empid':'EMP001','phone':'9876543210','password':'newpass12','cpassword':'newpass12'})
        self.assertFalse(self.client.login(username='CMP1111_EMP001', password='newpass12'))

    def test_05_employee_login_and_company_login_are_separate(self):
        company=make_company()
        make_employee(company, activate=True)
        r=self.client.post(reverse('employee_login'), {'ccode':'CMP1111','empid':'EMP001','password':'emp12345'})
        self.assertRedirects(r, reverse('employee_dashboard'))
        self.client.logout()
        # employee username used in company login must fail
        self.client.post(reverse('company_login'), {'username':'CMP1111_EMP001','password':'emp12345'})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_06_inactive_employee_cannot_login(self):
        company=make_company()
        emp=make_employee(company, activate=True)
        emp.is_active=False; emp.save()
        self.client.post(reverse('employee_login'), {'ccode':'CMP1111','empid':'EMP001','password':'emp12345'})
        self.assertNotIn('_auth_user_id', self.client.session)


class PrivacyTests(TestCase):
    def setUp(self):
        self.c1=make_company()
        self.c2=make_company(name='Other Co', username='boss2', ccode='CMP2222')
        self.e1=make_employee(self.c1, empid='EMP001', name='Ravi', activate=True)
        self.e2=make_employee(self.c1, empid='EMP002', name='Sita', activate=True)
        self.e3=make_employee(self.c2, empid='EMP001', name='Outsider', activate=True)

    def test_07_anonymous_user_is_redirected(self):
        for name in ['company_dashboard','employee_dashboard','employee_list','scanner','my_qr','slip_list']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)

    def test_08_employee_cannot_open_company_pages(self):
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        for name in ['company_dashboard','employee_list','scanner','attendance_list','slip_list','manage_leaves','monthly_report','company_settings']:
            r=self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302, name)

    def test_09_company_cannot_open_employee_pages(self):
        self.client.login(username='boss', password='pass1234')
        for name in ['employee_dashboard','my_qr','my_attendance','my_leaves','my_slips']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)

    def test_10_company_cannot_see_other_company_employee(self):
        self.client.login(username='boss', password='pass1234')
        self.assertEqual(self.client.get(reverse('employee_detail', args=[self.e3.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('employee_edit', args=[self.e3.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse('employee_delete', args=[self.e3.id])).status_code, 404)
        self.assertTrue(Employee.objects.filter(pk=self.e3.id).exists())

    def test_11_employee_list_shows_only_own_company(self):
        self.client.login(username='boss', password='pass1234')
        r=self.client.get(reverse('employee_list'))
        self.assertContains(r, 'Ravi')
        self.assertNotContains(r, 'Outsider')

    def test_12_employee_sees_only_own_attendance(self):
        today=date.today()
        Attendance.objects.create(employee=self.e1, date=today, status='Present')
        Attendance.objects.create(employee=self.e2, date=today, status='Absent')
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        r=self.client.get(reverse('my_attendance'))
        self.assertEqual(r.context['present'], 1)
        self.assertEqual(r.context['absent'], 0)

    def test_13_employee_cannot_cancel_other_employees_leave(self):
        leave=Leave.objects.create(employee=self.e2, leave_type='Casual', from_date=date.today(), to_date=date.today(), reason='x')
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        r=self.client.post(reverse('leave_cancel', args=[leave.id]))
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Leave.objects.filter(pk=leave.id).exists())

    def test_14_company_cannot_approve_other_company_leave(self):
        leave=Leave.objects.create(employee=self.e3, leave_type='Casual', from_date=date.today(), to_date=date.today(), reason='x')
        self.client.login(username='boss', password='pass1234')
        self.assertEqual(self.client.post(reverse('leave_action', args=[leave.id,'approve'])).status_code, 404)
        leave.refresh_from_db(); self.assertEqual(leave.status, 'Pending')

    def test_15_change_password(self):
        self.client.login(username='CMP1111_EMP001', password='emp12345')
        self.client.post(reverse('change_password'), {'old':'emp12345','new':'brandnew1','confirm':'brandnew1'})
        self.client.logout()
        self.assertTrue(self.client.login(username='CMP1111_EMP001', password='brandnew1'))
