from django.contrib import admin

# Register your models here.
from employees.models import *

admin.site.register(Department)
admin.site.register(Employee)
