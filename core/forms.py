import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .models import Project

User = get_user_model()


class PhoneValidationMixin:
    """Миксин для валидации телефона."""

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if not phone:
            return phone

        if not re.match(r'^(8|\+7)\d{10}$', phone):
            raise ValidationError(
                'Телефон должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX'
            )

        if phone.startswith('8'):
            phone = '+7' + phone[1:]

        qs = User.objects.filter(phone=phone)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError(
                'Пользователь с таким номером телефона уже существует.'
            )

        return phone


class GithubValidationMixin:
    """Миксин для проверки ссылки на Github."""

    def clean_github_url(self):
        url = self.cleaned_data.get('github_url')
        if url and 'github.com' not in url.lower():
            raise ValidationError('Ссылка должна вести именно на Github.')
        return url


class TeamFinderRegisterForm(PhoneValidationMixin, forms.ModelForm):
    """Форма регистрации."""

    password = forms.CharField(widget=forms.PasswordInput, label='Пароль')

    class Meta:
        model = User
        fields = ('name', 'surname', 'email', 'password', 'phone')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Форма входа с переопределенными ошибками."""

    def confirm_login_allowed(self, user):
        pass

    error_messages = {
        'invalid_login': 'Неверный имейл или пароль',
        'inactive': 'Этот аккаунт неактивен.',
    }


class UserProfileForm(
    PhoneValidationMixin, GithubValidationMixin, forms.ModelForm
):
    """Форма редактирования профиля."""

    class Meta:
        model = User
        fields = ('name', 'surname', 'avatar', 'about', 'phone', 'github_url')


class ProjectForm(GithubValidationMixin, forms.ModelForm):
    """Форма создания и редактирования проекта."""

    class Meta:
        model = Project
        fields = ('name', 'description', 'github_url', 'status')
        widgets = {'status': forms.Select(choices=Project.STATUS_CHOICES)}
