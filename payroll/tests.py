from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse

from accounts.testutils import make_company, make_employee, mark
from leaves.models import Leave
from payroll.models import SalarySlip
from payroll.utils import calculate_salary, count_working_days, predict_salary

# February 2026 has 28 days and 4 Sundays (1, 8, 15, 22) -> 24 working days.
# Salary 24000 -> per day salary is exactly 1000, so the answers are easy to check.
WORK_DAYS=[2,3,4,5,6,7, 9,10,11,12,13,14, 16,17,18,19,20,21, 23,24,25,26,27,28]
Y, M=2026, 2


class SalaryCalculationTests(TestCase):
    def setUp(self):
        self.company=make_company()
        self.emp=make_employee(self.company, salary=24000)

    def test_01_working_days_february_2026(self):
        self.assertEqual(count_working_days(date(2026,2,1), date(2026,2,28)), 24)

    def test_02_working_days_leap_year_february_2028(self):
        self.assertEqual(count_working_days(date(2028,2,1), date(2028,2,29)), 25)

    def test_03_full_month_present(self):
        mark(self.emp, Y, M, WORK_DAYS, 'Present')
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['net_salary'], Decimal('24000.00'))
        self.assertEqual(s['absent_days'], 0)

    def test_04_all_absent_gives_zero(self):
        mark(self.emp, Y, M, WORK_DAYS, 'Absent')
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['net_salary'], Decimal('0.00'))
        self.assertEqual(s['absent_days'], 24)

    def test_05_no_attendance_records_means_absent(self):
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['absent_days'], 24)
        self.assertEqual(s['net_salary'], Decimal('0.00'))

    def test_06_half_days_count_as_half(self):
        mark(self.emp, Y, M, WORK_DAYS[:20], 'Present')
        mark(self.emp, Y, M, WORK_DAYS[20:], 'Half Day')       # 4 half days
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['paid_days'], Decimal('22.0'))
        self.assertEqual(s['net_salary'], Decimal('22000.00'))

    def test_07_paid_leave_is_paid(self):
        leave=Leave.objects.create(employee=self.emp, leave_type='Casual', from_date=date(2026,2,23),
                                   to_date=date(2026,2,28), reason='trip', status='Approved')
        mark(self.emp, Y, M, WORK_DAYS[:20], 'Present')
        mark(self.emp, Y, M, WORK_DAYS[20:], 'Leave', leave=leave)
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['leave_days'], 4)
        self.assertEqual(s['net_salary'], Decimal('24000.00'))

    def test_08_unpaid_leave_is_not_paid(self):
        leave=Leave.objects.create(employee=self.emp, leave_type='Unpaid', from_date=date(2026,2,23),
                                   to_date=date(2026,2,28), reason='personal', status='Approved')
        mark(self.emp, Y, M, WORK_DAYS[:20], 'Present')
        mark(self.emp, Y, M, WORK_DAYS[20:], 'Leave', leave=leave)
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['leave_days'], 0)
        self.assertEqual(s['unpaid_leave'], 4)
        self.assertEqual(s['net_salary'], Decimal('20000.00'))

    def test_09_allowances_added_and_deductions_removed(self):
        mark(self.emp, Y, M, WORK_DAYS, 'Present')
        s=calculate_salary(self.emp, M, Y, allowances=2000, deductions=500)
        self.assertEqual(s['net_salary'], Decimal('25500.00'))

    def test_10_net_salary_never_negative(self):
        mark(self.emp, Y, M, WORK_DAYS[:2], 'Present')         # earns 2000
        s=calculate_salary(self.emp, M, Y, deductions=5000)
        self.assertEqual(s['net_salary'], Decimal('0.00'))

    def test_11_sunday_attendance_is_ignored(self):
        mark(self.emp, Y, M, WORK_DAYS, 'Present')
        mark(self.emp, Y, M, [1,8], 'Present')                 # Sundays
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['paid_days'], Decimal('24'))
        self.assertEqual(s['net_salary'], Decimal('24000.00'))

    def test_12_joined_in_middle_of_month(self):
        emp=make_employee(self.company, empid='EMP002', name='New Joiner', salary=24000, joining=date(2026,2,16))
        mark(emp, Y, M, [16,17,18,19,20,21,23,24,25,26], 'Present')
        s=calculate_salary(emp, M, Y)
        self.assertEqual(s['absent_days'], 2)                  # only 12 working days after joining
        self.assertEqual(s['net_salary'], Decimal('10000.00'))

    def test_13_rounding_to_two_decimals(self):
        emp=make_employee(self.company, empid='EMP003', name='Round', salary=25000)
        mark(emp, Y, M, [2,3,4], 'Present')
        s=calculate_salary(emp, M, Y)
        self.assertEqual(s['per_day'], Decimal('1041.67'))
        self.assertEqual(s['net_salary'], Decimal('3125.01'))

    def test_14_mixed_present_half_leave_absent(self):
        leave=Leave.objects.create(employee=self.emp, leave_type='Sick', from_date=date(2026,2,2),
                                   to_date=date(2026,2,3), reason='fever', status='Approved')
        mark(self.emp, Y, M, WORK_DAYS[0:2], 'Leave', leave=leave)      # 2 paid leave
        mark(self.emp, Y, M, WORK_DAYS[2:12], 'Present')                # 10 present
        mark(self.emp, Y, M, WORK_DAYS[12:16], 'Half Day')              # 4 half = 2 days
        mark(self.emp, Y, M, WORK_DAYS[16:18], 'Absent')                # 2 absent
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['paid_days'], Decimal('14.0'))
        self.assertEqual(s['net_salary'], Decimal('14000.00'))
        self.assertEqual(s['absent_days'], 24-10-4-2)

    def test_15_only_this_employee_attendance_is_used(self):
        other=make_employee(self.company, empid='EMP004', name='Other')
        mark(other, Y, M, WORK_DAYS, 'Present')
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['net_salary'], Decimal('0.00'))

    def test_16_only_that_month_is_used(self):
        mark(self.emp, 2026, 3, [2,3,4,5], 'Present')
        s=calculate_salary(self.emp, M, Y)
        self.assertEqual(s['present_days'], 0)

    def test_17_prediction_full_attendance(self):
        mark(self.emp, Y, M, [2,3,4,5,6,7,9,10], 'Present')
        p=predict_salary(self.emp, today=date(2026,2,11))
        self.assertEqual(p['elapsed'], 8)
        self.assertEqual(p['expected_salary'], Decimal('24000.00'))

    def test_18_prediction_half_attendance(self):
        mark(self.emp, Y, M, [2,3,4,5], 'Present')
        mark(self.emp, Y, M, [6,7,9,10], 'Absent')
        p=predict_salary(self.emp, today=date(2026,2,11))
        self.assertEqual(p['rate'], 50)
        self.assertEqual(p['expected_salary'], Decimal('12000.00'))


class SlipViewTests(TestCase):
    def setUp(self):
        self.company=make_company()
        self.emp=make_employee(self.company, salary=24000)
        mark(self.emp, Y, M, WORK_DAYS, 'Present')
        self.client.login(username='boss', password='pass1234')

    def test_19_generate_slip_creates_slip(self):
        self.client.post(reverse('generate_slip'), {'month':M,'year':Y,'employee':'all','allowances':'0','deductions':'0'})
        slip=SalarySlip.objects.get(employee=self.emp, month=M, year=Y)
        self.assertEqual(slip.net_salary, Decimal('24000.00'))

    def test_20_generating_twice_does_not_duplicate(self):
        for i in range(2):
            self.client.post(reverse('generate_slip'), {'month':M,'year':Y,'employee':'all','allowances':'0','deductions':'0'})
        self.assertEqual(SalarySlip.objects.filter(employee=self.emp).count(), 1)

    def test_21_editing_slip_recalculates_net(self):
        self.client.post(reverse('generate_slip'), {'month':M,'year':Y,'employee':'all','allowances':'0','deductions':'0'})
        slip=SalarySlip.objects.get()
        self.client.post(reverse('slip_edit', args=[slip.id]), {'allowances':'1000','deductions':'250'})
        slip.refresh_from_db()
        self.assertEqual(slip.net_salary, Decimal('24750.00'))

    def test_22_future_month_slip_is_rejected(self):
        self.client.post(reverse('generate_slip'), {'month':1,'year':2099,'employee':'all','allowances':'0','deductions':'0'})
        self.assertEqual(SalarySlip.objects.count(), 0)

    def test_23_pdf_and_csv_download(self):
        self.client.post(reverse('generate_slip'), {'month':M,'year':Y,'employee':'all','allowances':'0','deductions':'0'})
        slip=SalarySlip.objects.get()
        r=self.client.get(reverse('slip_pdf', args=[slip.id]))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b'%PDF'))
        r=self.client.get(reverse('report_csv')+f'?month={M}&year={Y}')
        self.assertIn('Ravi Kumar', r.content.decode())

    def test_24_employee_can_open_only_own_slip(self):
        self.client.post(reverse('generate_slip'), {'month':M,'year':Y,'employee':'all','allowances':'0','deductions':'0'})
        other=make_employee(self.company, empid='EMP009', name='Other Person', activate=True)
        mark(other, Y, M, WORK_DAYS, 'Present')
        self.client.post(reverse('generate_slip'), {'month':M,'year':Y,'employee':str(other.id),'allowances':'0','deductions':'0'})
        my_slip=SalarySlip.objects.get(employee=self.emp)
        other_slip=SalarySlip.objects.get(employee=other)
        self.client.logout()
        self.client.login(username='CMP1111_EMP009', password='emp12345')
        self.assertEqual(self.client.get(reverse('slip_view', args=[other_slip.id])).status_code, 200)
        self.assertEqual(self.client.get(reverse('slip_view', args=[my_slip.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('slip_pdf', args=[my_slip.id])).status_code, 404)
