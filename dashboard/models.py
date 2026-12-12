from django.db import models

# Create your models here.
from accounts.models import Company


class Announcement(models.Model):
    company=models.ForeignKey(Company, on_delete=models.CASCADE)
    title=models.CharField(max_length=150)
    message=models.TextField()
    created_on=models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering=['-created_on']

    def __str__(self):
        return self.title
