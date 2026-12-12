from django.db import models
from django.contrib.auth.models import User
from datetime import time

# Create your models here.

# Company = the company side. One company has one owner (admin user).
# ccode is the company code, employees need this code to activate their account.
class Company(models.Model):
    owner=models.OneToOneField(User, on_delete=models.CASCADE)
    cname=models.CharField(max_length=100)
    ccode=models.CharField(max_length=10, unique=True)
    shift_start=models.TimeField(default=time(9,30))
    grace_minutes=models.IntegerField(default=15)
    full_hours=models.DecimalField(max_digits=4, decimal_places=2, default=8)
    half_hours=models.DecimalField(max_digits=4, decimal_places=2, default=4)
    created_on=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.ccode} - {self.cname}'
