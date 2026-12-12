from django.db import models

# Create your models here.
from employees.models import Employee


class SalarySlip(models.Model):
    employee=models.ForeignKey(Employee, on_delete=models.CASCADE)
    month=models.IntegerField()
    year=models.IntegerField()
    working_days=models.IntegerField()
    present_days=models.IntegerField(default=0)
    half_days=models.IntegerField(default=0)
    leave_days=models.IntegerField(default=0)       # paid leave days
    absent_days=models.IntegerField(default=0)
    paid_days=models.DecimalField(max_digits=5, decimal_places=1)
    basic=models.DecimalField(max_digits=10, decimal_places=2)
    per_day=models.DecimalField(max_digits=10, decimal_places=2)
    allowances=models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deductions=models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_salary=models.DecimalField(max_digits=10, decimal_places=2)
    generated_on=models.DateTimeField(auto_now=True)

    class Meta:
        unique_together=('employee','month','year')
        ordering=['-year','-month','employee__name']

    def __str__(self):
        return f'{self.employee.name} - {self.month}/{self.year}'
