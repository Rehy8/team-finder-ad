import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core.forms import TeamFinderRegisterForm, UserProfileForm
from core.models import Project

User = get_user_model()


class BaseMediaTestCase(TestCase):
    """
    Базовый класс для тестов.
    Перенаправляет сохранение ватарок во временную папку
    и автоматически удаляет её после завершения тестов, не засоряя проект.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temp_media_dir = tempfile.mkdtemp()
        cls.override_media = override_settings(MEDIA_ROOT=cls.temp_media_dir)
        cls.override_media.enable()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_media_dir, ignore_errors=True)
        cls.override_media.disable()
        super().tearDownClass()


class FormsTestCase(BaseMediaTestCase):
    """Тестирование строгой валидации форм согласно ТЗ."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='existing@example.com',
            name='Петр',
            surname='Петров',
            phone='+79990000000',
            password='password123',
        )

    def test_valid_registration_form(self):
        """Форма регистрации с правильными данными."""
        form_data = {
            'email': 'new@example.com',
            'name': 'Сергей',
            'surname': 'Филимонов',
            'phone': '89991112233',
            'password': 'securepassword',
        }
        form = TeamFinderRegisterForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_phone_format(self):
        """Проверка ошибки при неверном формате телефона."""
        form_data = {
            'email': 'fail@example.com',
            'name': 'Сергей',
            'surname': 'Филимонов',
            'phone': '9991112233',
            'password': 'password',
        }
        form = TeamFinderRegisterForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)
        self.assertEqual(
            form.errors['phone'][0],
            'Телефон должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX',
        )

    def test_duplicate_phone(self):
        """Проверка ошибки при использовании уже существующего телефона."""
        form_data = {
            'email': 'duplicate@example.com',
            'name': 'Сергей',
            'surname': 'Филимонов',
            'phone': '+79990000000',
            'password': 'password',
        }
        form = TeamFinderRegisterForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)

    def test_github_url_validation(self):
        """Проверка валидации ссылки на GitHub в профиле."""
        form_data = {
            'name': 'Анна',
            'surname': 'Иванова',
            'phone': '+79991112233',
            'github_url': 'https://gitlab.com/username',
        }
        form = UserProfileForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('github_url', form.errors)


class ModelsTestCase(BaseMediaTestCase):
    """Тестирование логики моделей базы данных и менеджера пользователей."""

    def test_create_user(self):
        """Проверка создания обычного пользователя через кастомный менеджер."""
        user = User.objects.create_user(
            email='test@example.com',
            name='Анна',
            surname='Иванова',
            phone='+79991234567',
            password='testpassword123',
        )
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.name, 'Иван')
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(bool(user.avatar))

    def test_create_superuser(self):
        """Проверка создания суперпользователя."""
        admin = User.objects.create_superuser(
            email='admin@example.com',
            name='Админ',
            surname='Админов',
            phone='89991234567',
            password='adminpassword',
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)


class ViewsTestCase(BaseMediaTestCase):
    """Тестирование маршрутов, прав доступа и JSON-ответов."""

    def setUp(self):
        self.client = Client()

        self.owner = User.objects.create_user(
            email='owner@test.com',
            name='Владелец',
            surname='Тестов',
            phone='+79001002030',
            password='pass',
        )

        self.user = User.objects.create_user(
            email='user@test.com',
            name='Юзер',
            surname='Тестов',
            phone='+79001002031',
            password='pass',
        )

        self.project = Project.objects.create(
            name='Тестовый проект',
            description='Описание',
            owner=self.owner,
            status='open',
        )
        self.project.participants.add(self.owner)

    def test_project_list_access(self):
        """Проверка доступа к главной странице гостем."""
        response = self.client.get(reverse('project_list'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('projects', response.context)

    def test_create_project_redirects_anonymous(self):
        """Гость не может создать проект, его перенаправляет на логин."""
        response = self.client.get(reverse('project_create'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_toggle_favorite_json_response(self):
        """Проверка логики добавления в избранное и JSON-ответа."""
        self.client.force_login(self.user)
        url = reverse('toggle_favorite', kwargs={'pk': self.project.pk})

        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            str(response.content, encoding='utf8'),
            {'status': 'ok', 'favorited': True},
        )
        self.assertTrue(self.project in self.user.favorites.all())

        response2 = self.client.post(url)
        self.assertEqual(response2.status_code, 200)
        self.assertJSONEqual(
            str(response2.content, encoding='utf8'),
            {'status': 'ok', 'favorited': False},
        )
        self.assertFalse(self.project in self.user.favorites.all())

    def test_complete_project_permission(self):
        """Проверка, что чужой пользователь не может завершить проект."""
        self.client.force_login(self.user)
        url = reverse('project_complete', kwargs={'pk': self.project.pk})
        response = self.client.post(url)

        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.owner)
        response_owner = self.client.post(url)
        self.assertEqual(response_owner.status_code, 200)
        self.assertJSONEqual(
            str(response_owner.content, encoding='utf8'),
            {'status': 'ok', 'project_status': 'closed'},
        )

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, 'closed')
