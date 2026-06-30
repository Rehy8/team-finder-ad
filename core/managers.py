from django.contrib.auth.models import BaseUserManager


class UserManager(BaseUserManager):
    """
    Бизнес-логика управления пользователями.
    Адаптирована под авторизацию по email и кастомные поля имени/фамилии.
    """

    def create_user(
        self, email, name, surname, phone, password=None, **extra_fields
    ):
        if not email:
            raise ValueError('Обязательное поле: email')
        email = self.normalize_email(email)
        extra_fields.setdefault('is_active', True)
        user = self.model(
            email=email,
            name=name,
            surname=surname,
            phone=phone,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email, name, surname, phone, password=None, **extra_fields
    ):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(
            email, name, surname, phone, password, **extra_fields
        )
