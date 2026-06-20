from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.SudokuLoginView.as_view(), name='login'),
    path('logout/', views.SudokuLogoutView.as_view(), name='logout'),
    path('password_reset/', auth_views.PasswordResetView.as_view(
        template_name='sudoku/password_reset.html',
        email_template_name='sudoku/password_reset_email.html',
        subject_template_name='sudoku/password_reset_subject.txt',
        success_url=reverse_lazy('password_reset_done')
    ), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='sudoku/password_reset_done.html'
    ), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='sudoku/password_reset_confirm.html',
        success_url=reverse_lazy('password_reset_complete')
    ), name='password_reset_confirm'),
    path('password_reset/complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='sudoku/password_reset_complete.html'
    ), name='password_reset_complete'),
    path('password_change/', auth_views.PasswordChangeView.as_view(
        template_name='sudoku/password_change.html',
        success_url=reverse_lazy('password_change_done')
    ), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='sudoku/password_change_done.html'
    ), name='password_change_done'),

    path('game/new/', views.new_game, name='new_game'),
    path('game/<int:game_id>/', views.game_view, name='game'),
    path('game/<int:game_id>/save/', views.save_progress, name='save_progress'),
    path('game/<int:game_id>/check/', views.check_solution, name='check_solution'),
    path('game/<int:game_id>/hint/', views.get_hint, name='get_hint'),
    path('game/<int:game_id>/validate/', views.validate_board, name='validate_board'),
    path('game/<int:game_id>/reset/', views.reset_game, name='reset_game'),
    path('game/<int:game_id>/abandon/', views.abandon_game, name='abandon_game'),

    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('leaderboard/', views.leaderboard_view, name='leaderboard'),
    path('achievements/', views.achievements_view, name='achievements'),
    path('statistics/', views.statistics_view, name='statistics'),
    path('profile/', views.profile_view, name='profile'),
    path('tutorial/', views.tutorial_view, name='tutorial'),
    path('tutorial/complete/', views.complete_tutorial, name='complete_tutorial'),
    path('learning-path/', views.learning_path_view, name='learning_path'),
    path('learning-path/<slug:slug>/', views.learning_lesson_view, name='learning_lesson'),
    path('daily-challenge/', views.daily_challenge_view, name='daily_challenge'),
    path('custom-puzzle/', views.custom_puzzle_view, name='custom_puzzle'),
    path('custom/<str:share_code>/', views.custom_share_view, name='custom_share'),
    path(
        'delete-game/<int:game_id>/',
        views.delete_game,
        name='delete_game'
    ),
]