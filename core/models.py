import random
from io import BytesIO

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.files.base import ContentFile
from django.db import models
from django.urls import reverse
from PIL import Image, ImageDraw, ImageFont

from .constants import (
    AVATAR_FONT_SIZE,
    AVATAR_SIZE,
    AVATAR_TEXT_COLOR,
    PROJECT_NAME_MAX_LENGTH,
    PROJECT_STATUS_CLOSED,
    PROJECT_STATUS_MAX_LENGTH,
    PROJECT_STATUS_OPEN,
    SKILL_NAME_MAX_LENGTH,
    USER_ABOUT_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_PHONE_MAX_LENGTH,
    USER_SURNAME_MAX_LENGTH,
    AvatarColors,
)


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


class Skill(models.Model):
    """Справочник профессиональных навыков и технологий."""

    name = models.CharField(
        max_length=SKILL_NAME_MAX_LENGTH,
        unique=True,
        verbose_name='Название навыка',
    )

    class Meta:
        verbose_name = 'Навык'
        verbose_name_plural = 'Навыки'

    def __str__(self) -> str:
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    """Кастомизированная модель пользователя TeamFinder."""

    email = models.EmailField(
        unique=True, verbose_name='адрес электронной почты'
    )

    name = models.CharField(
        max_length=USER_NAME_MAX_LENGTH, verbose_name='имя пользователя'
    )

    surname = models.CharField(
        max_length=USER_SURNAME_MAX_LENGTH, verbose_name='фамилия пользователя'
    )

    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        verbose_name='аватарка пользователя',
    )

    phone = models.CharField(
        max_length=USER_PHONE_MAX_LENGTH, verbose_name='номер телефона'
    )

    github_url = models.URLField(
        blank=True, null=True, verbose_name='ссылка на Github'
    )

    about = models.TextField(
        max_length=USER_ABOUT_MAX_LENGTH,
        blank=True,
        null=True,
        verbose_name='описание профиля',
    )

    is_active = models.BooleanField(
        default=True, verbose_name='активный пользователь'
    )

    is_staff = models.BooleanField(default=False, verbose_name='администратор')

    date_joined = models.DateTimeField(
        auto_now_add=True, verbose_name='дата регистрации'
    )

    skills = models.ManyToManyField(
        Skill, blank=True, related_name='users', verbose_name='Навыки'
    )

    favorites = models.ManyToManyField(
        'Project',
        blank=True,
        related_name='interested_users',
        verbose_name='Избранные проекты',
    )

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name', 'surname', 'phone']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['-date_joined']

    def __str__(self) -> str:
        return f'{self.name} {self.surname} ({self.email})'

    def get_absolute_url(self) -> str:
        """URL для отображения в адмнике."""
        return reverse('user_detail', kwargs={'pk': self.pk})

    def save(self, *args, **kwargs) -> None:
        """Автогенерация плейсхолдера аватара при его отсутствии."""
        if not self.avatar:
            self.generate_avatar()
        super().save(*args, **kwargs)

    def generate_avatar(self) -> None:
        """Генерация PNG-изображения на основе первой буквы имени."""
        bg_colors = [color.value for color in AvatarColors]
        bg_color = random.choice(bg_colors)

        letter: str = self.name[0].upper() if self.name else 'U'
        width, height = AVATAR_SIZE

        img = Image.new('RGB', AVATAR_SIZE, color=bg_color)
        draw = ImageDraw.Draw(img)

        try:
            font = ImageFont.truetype('arial.ttf', AVATAR_FONT_SIZE)
        except IOError:
            try:
                font = ImageFont.load_default(size=AVATAR_FONT_SIZE)
            except TypeError:
                font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), letter, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        x = (width - text_width) / 2
        y = (height - text_height) / 2 - 10

        draw.text((x, y), letter, fill=AVATAR_TEXT_COLOR, font=font)

        buffer = BytesIO()
        img.save(buffer, format='PNG')

        file_name = f'avatar_{self.email.split("@")[0]}.png'
        self.avatar.save(file_name, ContentFile(buffer.getvalue()), save=False)


class Project(models.Model):
    """Модель публикации и управления Pet-проектами."""

    STATUS_CHOICES = [
        (PROJECT_STATUS_OPEN, 'Open'),
        (PROJECT_STATUS_CLOSED, 'Closed'),
    ]

    name = models.CharField(
        max_length=PROJECT_NAME_MAX_LENGTH, verbose_name='название проекта'
    )

    description = models.TextField(
        blank=True, null=True, verbose_name='описание проекта'
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owned_projects',
        verbose_name='автор проекта',
    )

    created_at = models.DateTimeField(
        auto_now_add=True, verbose_name='дата создания проекта'
    )

    github_url = models.URLField(
        blank=True, null=True, verbose_name='ссылка на Github'
    )

    status = models.CharField(
        max_length=PROJECT_STATUS_MAX_LENGTH,
        choices=STATUS_CHOICES,
        default=PROJECT_STATUS_OPEN,
        verbose_name='статус проекта',
    )

    participants = models.ManyToManyField(
        User,
        blank=True,
        related_name='participated_projects',
        verbose_name='участники проекта',
    )

    class Meta:
        verbose_name = 'Проект'
        verbose_name_plural = 'Проекты'

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        """URL для отображения в адмнике."""
        return reverse('project_detail', kwargs={'pk': self.pk})
