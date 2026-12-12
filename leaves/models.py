from datetime import timedelta
from django.db import models

# Create your models here.
from employees.models import Employee


class Leave(models.Model):
    TYPES=[('Casual','Casual Leave'),('Sick','Sick Leave'),('Earned','Earned Leave'),('Unpaid','Unpaid Leave')]
    STATUS=[('Pending','Pending'),('Approved','Approved'),('Rejected','Rejected')]

    employee=models.ForeignKey(Employee, on_delete=models.CASCADE)
    leave_type=models.CharField(max_length=10, choices=TYPES)
    from_date=models.DateField()
    to_date=models.DateField()
    reason=models.CharField(max_length=300)
    status=models.CharField(max_length=10, choices=STATUS, default='Pending')
    applied_on=models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering=['-applied_on']

    def total_days(self):
        return (self.to_date-self.from_date).days+1

    def dates(self):
        # all dates of the leave except Sundays
        out=[]
        d=self.from_date
        while d<=self.to_date:
            if d.weekday()!=6:
                out.append(d)
            d+=timedelta(days=1)
        return out

    def __str__(self):
        return f'{self.employee.name} - {self.leave_type} ({self.status})'
