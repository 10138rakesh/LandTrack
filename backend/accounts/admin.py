from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import UserProfile

User = get_user_model()


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    extra = 0


admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]
    list_display = ["username", "email", "first_name", "last_name", "is_staff", "role_names", "profile_district"]
    list_filter = BaseUserAdmin.list_filter + ("profile__district",)

    @admin.display(description="Groups")
    def role_names(self, obj):
        return ", ".join(obj.groups.values_list("name", flat=True))

    @admin.display(description="District", ordering="profile__district__name")
    def profile_district(self, obj):
        return getattr(getattr(obj, "profile", None), "district", None)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("profile__district")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "district", "phone"]
    list_filter = ["district"]
    search_fields = ["user__username", "user__first_name", "user__last_name", "phone"]
