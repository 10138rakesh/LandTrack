from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    district = models.ForeignKey(
        "districts.District", null=True, blank=True, on_delete=models.SET_NULL, related_name="profiles"
    )
    phone = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return f"Profile of {self.user.get_username()}"
