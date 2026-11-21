from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.db import transaction

from .roles import CITIZEN

User = get_user_model()


class CitizenRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=30, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=True)
        user.profile.phone = self.cleaned_data.get("phone", "")
        user.profile.save()
        user.groups.add(Group.objects.get_or_create(name=CITIZEN)[0])
        return user
