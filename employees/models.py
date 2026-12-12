from django.db import models

# Create your models here.
from django.contrib.auth.models import User
from accounts.models import Company


class Department(models.Model):
    company=models.ForeignKey(Company, on_delete=models.CASCADE)
    dname=models.CharField(max_length=100)
    deptno=models.IntegerField()

    class Meta:
        unique_together=('company','deptno')
        ordering=['deptno']

    def __str__(self):
        return self.dname


class Employee(models.Model):
    company=models.ForeignKey(Company, on_delete=models.CASCADE)
    # user is empty until the employee activates his account
    user=models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    empid=models.CharField(max_length=40)
    name=models.CharField(max_length=100)
    email=models.EmailField(blank=True)
    dname=models.ForeignKey(Department, on_delete=models.PROTECT)
    job=models.CharField(max_length=50)
    phone=models.CharField(max_length=15)
    salary=models.DecimalField(max_digits=10, decimal_places=2)
    profile_photo=models.ImageField(upload_to='employees_photos/', blank=True, null=True)
    joining_date=models.DateField()
    is_active=models.BooleanField(default=True)

    class Meta:
        unique_together=('company','empid')
        ordering=['empid']

    def __str__(self):
        return f'{self.empid} - {self.name}'
