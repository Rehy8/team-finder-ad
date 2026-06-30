from django.urls import include, path

from . import views

projects_urls = [
    path('list/', views.ProjectListView.as_view(), name='project_list'),
    path(
        'favorites/',
        views.FavoriteProjectsView.as_view(),
        name='favorite_projects',
    ),
    path(
        'create-project/',
        views.ProjectCreateView.as_view(),
        name='project_create',
    ),
    path(
        '<int:project_id>/',
        views.ProjectDetailView.as_view(),
        name='project_detail',
    ),
    path(
        '<int:project_id>/edit/',
        views.ProjectUpdateView.as_view(),
        name='project_edit',
    ),
    path(
        '<int:project_id>/toggle-favorite/',
        views.ToggleFavoriteView.as_view(),
        name='toggle_favorit e',
    ),
    path(
        '<int:project_id>/toggle-participate/',
        views.ToggleParticipateView.as_view(),
        name='toggle_participate',
    ),
    path(
        '<int:project_id>/complete/',
        views.CompleteProjectView.as_view(),
        name='project_complete',
    ),
]

users_urls = [
    path('list/', views.UserListView.as_view(), name='user_list'),
    path('<int:user_id>/', views.UserDetailView.as_view(), name='user_detail'),
    path(
        'edit-profile/', views.ProfileEditView.as_view(), name='profile_edit'
    ),
    path('register/', views.UserRegisterView.as_view(), name='register'),
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.user_logout_view, name='logout'),
    path(
        'change-password/',
        views.UserPasswordChangeView.as_view(),
        name='password_change',
    ),
]

urlpatterns = [
    path('', views.RootRedirectView.as_view(), name='root_redirect'),
    path('projects/', include(projects_urls)),
    path('users/', include(users_urls)),
]
