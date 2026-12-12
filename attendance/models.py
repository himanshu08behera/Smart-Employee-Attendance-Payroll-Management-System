from datetime import datetime, timedelta
from django.db import models

# Create your models here.
from employees.models import Employee


class Attendance(models.Model):
    STATUS=[('Present','Present'),('Absent','Absent'),('Half Day','Half Day'),('Leave','Leave')]

    employee=models.ForeignKey(Employee, on_delete=models.CASCADE)
    date=models.DateField()
    check_in=models.TimeField(null=True, blank=True)
    check_out=models.TimeField(null=True, blank=True)
    status=models.CharField(max_length=10, choices=STATUS, default='Absent')
    leave=models.ForeignKey('leaves.Leave', on_delete=models.SET_NULL, null=True, blank=True)
    remarks=models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together=('employee','date')
        ordering=['-date']

    def hours_worked(self):
        # working hours between check in and check out
        if self.check_in and self.check_out:
            a=datetime.combine(self.date, self.check_in)
            b=datetime.combine(self.date, self.check_out)
            return round((b-a).total_seconds()/3600, 2)
        return None

    def is_late(self):
        if not self.check_in:
            return False
        c=self.employee.company
        limit=datetime.combine(self.date, c.shift_start)+timedelta(minutes=c.grace_minutes)
        return datetime.combine(self.date, self.check_in)>limit

    def in_office(self):
        # checked in but not checked out yet
        return bool(self.check_in) and not self.check_out

    def __str__(self):
        return f'{self.employee.name} - {self.date} - {self.status}'


# one QR token per employee per day, valid only for that date
class DailyQR(models.Model):
    employee=models.ForeignKey(Employee, on_delete=models.CASCADE)
    qr_date=models.DateField()
    token=models.CharField(max_length=64, unique=True)

    class Meta:
        unique_together=('employee','qr_date')

    def __str__(self):
        return f'{self.employee.empid} - {self.qr_date}'


# every scan is saved here, so company can see the movement of employees
class ScanLog(models.Model):
    employee=models.ForeignKey(Employee, on_delete=models.CASCADE)
    scanned_at=models.DateTimeField(auto_now_add=True)
    action=models.CharField(max_length=20)       # Check In / Check Out / Duplicate
    note=models.CharField(max_length=200, blank=True)

    class Meta:
        ordering=['-scanned_at']

    def __str__(self):
        return f'{self.employee.name} - {self.action}'
