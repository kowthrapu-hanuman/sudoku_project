from django.contrib import admin
from .models import Profile, SudokuGame, LeaderboardEntry


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'games_played', 'games_won', 'win_rate']
    search_fields = ['user__username']


@admin.register(SudokuGame)
class SudokuGameAdmin(admin.ModelAdmin):
    list_display = ['user', 'difficulty', 'status', 'time_taken', 'created_at']
    list_filter = ['difficulty', 'status']
    search_fields = ['user__username']


@admin.register(LeaderboardEntry)
class LeaderboardEntryAdmin(admin.ModelAdmin):
    list_display = ['user', 'difficulty', 'time_taken', 'score', 'created_at']
    list_filter = ['difficulty']
    ordering = ['-score']