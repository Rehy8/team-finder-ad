from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .constants import (
    PAGINATION_PER_PAGE,
    PROJECT_STATUS_CLOSED,
    PROJECT_STATUS_OPEN,
)
from .forms import (
    LoginForm,
    ProjectForm,
    TeamFinderRegisterForm,
    UserProfileForm,
)
from .models import Project, User


class RootRedirectView(View):
    """Редирект с корня на /projects/list/"""

    def get(self, request):
        return redirect('project_list')


class ProjectListView(ListView):
    """Главная страница всех проектов."""

    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'
    paginate_by = PAGINATION_PER_PAGE

    def get_queryset(self):
        return (
            Project.objects.select_related('owner')
            .prefetch_related('participants')
            .order_by('-created_at')
        )


class FavoriteProjectsView(LoginRequiredMixin, ListView):
    """Список проектов в избранном пользователя (только для авторизованных)."""

    template_name = 'projects/favorite_projects.html'
    context_object_name = 'projects'
    paginate_by = PAGINATION_PER_PAGE

    def get_queryset(self):
        return (
            self.request.user.favorites.select_related('owner')
            .prefetch_related('participants')
            .order_by('-created_at')
        )


class ProjectDetailView(DetailView):
    """Страница отдельного проекта."""

    model = Project
    template_name = 'projects/project-details.html'
    context_object_name = 'project'


class ProjectCreateView(LoginRequiredMixin, CreateView):
    """Создание проекта (с установкой is_edit=False)."""

    model = Project
    form_class = ProjectForm
    template_name = 'projects/create-project.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = False
        return context

    def form_valid(self, form):
        project = form.save(commit=False)
        project.owner = self.request.user
        project.save()
        project.participants.add(self.request.user)
        return redirect('project_detail', pk=project.pk)


class ProjectUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Редактирование проекта (с установкой is_edit=True)."""

    model = Project
    form_class = ProjectForm
    template_name = 'projects/create-project.html'

    def test_func(self):
        return self.get_object().owner == self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_edit'] = True
        return context

    def get_success_url(self):
        return reverse('project_detail', kwargs={'pk': self.object.pk})


class ToggleFavoriteView(LoginRequiredMixin, View):
    """Добавление/удаление из избранного (Возвращает JSON)."""

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)

        if is_favorited := request.user.favorites.filter(
            pk=project.pk
        ).exists():
            request.user.favorites.remove(project)
        else:
            request.user.favorites.add(project)

        return JsonResponse({'status': 'ok', 'favorited': not is_favorited})


class ToggleParticipateView(LoginRequiredMixin, View):
    """Отклик на участие в проекте."""

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)

        if project.participants.filter(pk=request.user.pk).exists():
            project.participants.remove(request.user)
        else:
            project.participants.add(request.user)

        return redirect('project_detail', pk=project.pk)


class CompleteProjectView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Завершение проекта автором (Возвращает JSON)."""

    def test_func(self):
        project = get_object_or_404(Project, pk=self.kwargs['pk'])
        return (
            self.request.user == project.owner
            and project.status == PROJECT_STATUS_OPEN
        )

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        project.status = PROJECT_STATUS_CLOSED
        project.save()
        return JsonResponse(
            {'status': 'ok', 'project_status': PROJECT_STATUS_CLOSED}
        )


class UserListView(ListView):
    """Список пользователей с логикой фильтрации Варианта 1 и пагинацией."""

    model = User
    template_name = 'users/participants.html'
    context_object_name = 'participants'
    paginate_by = PAGINATION_PER_PAGE

    def get_queryset(self):
        participants = User.objects.order_by('-id')
        active_skill = self.request.GET.get('filter')

        if active_skill and self.request.user.is_authenticated:
            if active_skill == 'favorites_authors':
                participants = participants.filter(
                    owned_projects__interested_users=self.request.user
                )
            elif active_skill == 'my_participations_authors':
                participants = participants.filter(
                    owned_projects__participants=self.request.user
                )
            elif active_skill == 'my_projects_fans':
                participants = participants.filter(
                    favorites__owner=self.request.user
                )
            elif active_skill == 'my_projects_participants':
                participants = participants.filter(
                    participated_projects__owner=self.request.user
                )

            participants = participants.distinct()
        return participants

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_filter'] = {
            'favorites_authors': 'Авторы избранных проектов',
            'my_participations_authors': 'Авторы проектов, в которых я участвую',
            'my_projects_fans': 'Пользователи, которым нравятся мои проекты',
            'my_projects_participants': 'Участники моих проектов',
        }
        context['active_skill'] = self.request.GET.get('filter')
        return context


class UserDetailView(DetailView):
    """Страница профиля пользователя."""

    model = User
    template_name = 'users/user-details.html'


class UserRegisterView(CreateView):
    """Регистрация аккаунта с автоматическим входом."""

    form_class = TeamFinderRegisterForm
    template_name = 'users/register.html'

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return redirect('project_list')


class UserLoginView(LoginView):
    """Вход с использованием формы и переопределенным шаблоном."""

    form_class = LoginForm
    template_name = 'users/login.html'

    def get_success_url(self):
        return reverse('project_list')


def user_logout_view(request):
    """ТЗ требует поддержку GET запроса для выхода."""
    logout(request)
    return redirect('project_list')


class ProfileEditView(LoginRequiredMixin, UpdateView):
    """Редактирование профиля."""

    model = User
    form_class = UserProfileForm
    template_name = 'users/edit_profile.html'

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse('user_detail', kwargs={'pk': self.request.user.pk})


class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    """Смена пароля с редиректом на профиль."""

    template_name = 'users/change_password.html'

    def get_success_url(self):
        return reverse('user_detail', kwargs={'pk': self.request.user.pk})
