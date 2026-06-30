from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Project, Skill

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Кастомная админ-панель для новой модели пользователя.
    """

    list_display = ('email', 'name', 'surname', 'phone', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    search_fields = ('email', 'name', 'surname', 'phone')
    ordering = ('email',)
    filter_horizontal = ('groups', 'user_permissions', 'skills')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (
            'Персональная информация',
            {
                'fields': (
                    'name',
                    'surname',
                    'phone',
                    'avatar',
                    'about',
                    'github_url',
                    'skills',
                )
            },
        ),
        (
            'Права доступа',
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                    'groups',
                    'user_permissions',
                )
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('email', 'name', 'surname', 'phone', 'password'),
            },
        ),
    )


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    """
    Настройка отображения проектов в админке.
    """

    list_display = ('name', 'owner', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name', 'owner__email', 'owner__name')


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    """
    Настройка отображения навыков в админке.
    """

    list_display = ('name',)
    search_fields = ('name',)
