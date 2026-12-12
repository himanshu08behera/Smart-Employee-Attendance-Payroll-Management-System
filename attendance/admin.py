from django.contrib import admin

# Register your models here.
from attendance.models import *

admin.site.register(Attendance)
admin.site.register(DailyQR)
admin.site.register(ScanLog)
