from datetime import date
from django.test import TestCase
from django.urls import reverse

from accounts.testutils import make_company, make_employee
from employees.models import Department, Employee


class EmployeeCrudTests(TestCase):
    def setUp(self):
        self.company=make_company()
        self.dept=Department.objects.create(company=self.company, dname='Sales', deptno=2)
        self.client.login(username='boss', password='pass1234')

    def form(self, **extra):
        data={'empid':'EMP100','name':'Anita Das','email':'a@x.com','dname':self.dept.id,'job':'Executive',
              'phone':'9876543210','salary':'30000','joining_date':'2026-01-10','is_active':'on'}
        data.update(extra)
        return data

    def test_01_add_employee(self):
        self.client.post(reverse('employee_add'), self.form())
        self.assertEqual(Employee.objects.get(empid='EMP100').company, self.company)

    def test_02_duplicate_empid_rejected(self):
        self.client.post(reverse('employee_add'), self.form())
        self.client.post(reverse('employee_add'), self.form(name='Someone Else'))
        self.assertEqual(Employee.objects.filter(empid='EMP100').count(), 1)

    def test_03_bad_phone_and_salary_rejected(self):
        self.client.post(reverse('employee_add'), self.form(phone='123'))
        self.client.post(reverse('employee_add'), self.form(empid='EMP101', salary='abc'))
        self.assertEqual(Employee.objects.count(), 0)

    def test_04_edit_employee(self):
        self.client.post(reverse('employee_add'), self.form())
        e=Employee.objects.get()
        self.client.post(reverse('employee_edit', args=[e.id]), self.form(name='Anita D', salary='35000'))
        e.refresh_from_db()
        self.assertEqual((e.name, int(e.salary)), ('Anita D', 35000))

    def test_05_delete_employee(self):
        self.client.post(reverse('employee_add'), self.form())
        e=Employee.objects.get()
        self.client.post(reverse('employee_delete', args=[e.id]))
        self.assertEqual(Employee.objects.count(), 0)

    def test_06_search_and_filter(self):
        make_employee(self.company, empid='EMP201', name='Pooja Kumari')
        e2=make_employee(self.company, empid='EMP202', name='Sumit Kumar')
        e2.dname=self.dept; e2.save()
        r=self.client.get(reverse('employee_list')+'?q=pooja')
        self.assertContains(r, 'Pooja'); self.assertNotContains(r, 'Sumit')
        r=self.client.get(reverse('employee_list')+f'?dept={self.dept.id}')
        self.assertContains(r, 'Sumit'); self.assertNotContains(r, 'Pooja')
        r=self.client.get(reverse('employee_list')+'?q=kumar&partial=1')
        self.assertNotContains(r, '<html')

    def test_07_cannot_delete_department_with_employees(self):
        self.client.post(reverse('employee_add'), self.form())
        self.client.post(reverse('department_delete', args=[self.dept.id]))
        self.assertTrue(Department.objects.filter(pk=self.dept.id).exists())

    def test_08_inactive_filter(self):
        e=make_employee(self.company, empid='EMP300', name='Gone Person')
        e.is_active=False; e.save()
        r=self.client.get(reverse('employee_list')+'?status=inactive')
        self.assertContains(r, 'Gone Person')
        r=self.client.get(reverse('employee_list')+'?status=active')
        self.assertNotContains(r, 'Gone Person')
