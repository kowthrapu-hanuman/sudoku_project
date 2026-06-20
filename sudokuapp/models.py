from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.templatetags.static import static
from django.conf import settings


class Achievement(models.Model):
    slug = models.SlugField(max_length=50, unique=True)
    title = models.CharField(max_length=100)
    description = models.TextField()
    icon = models.CharField(max_length=50, default='🏅')
    xp_reward = models.IntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class UserAvatar(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_avatars')
    image = models.ImageField(upload_to='user_avatars/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    @property
    def media_url(self):
        return self.image.url if self.image else ''

    def __str__(self):
        return f"{self.user.username}'s avatar - {self.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')}"


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    
    PRESET_AVATARS = [
        'avatar1.png',
        'avatar2.png',
        'avatar3.png',
        'avatar4.png',
        'avatar5.png',
    ]
    
    # Avatar field can store either a preset avatar filename or a UserAvatar's image filename (like 'user_avatars/xxx.png')
    avatar = models.CharField(
        max_length=255,
        default='avatar1.png'
    )
    
    # Custom avatar is still available for compatibility, but we'll use UserAvatar for new uploads
    custom_avatar = models.ImageField(
        upload_to='avatars/',
        null=True,
        blank=True,
        help_text='Upload a custom avatar image (optional)'
    )
    xp = models.IntegerField(default=0)
    level = models.IntegerField(default=1)
    daily_login_streak = models.IntegerField(default=0)
    win_streak = models.IntegerField(default=0)
    last_login_date = models.DateField(null=True, blank=True)
    completed_tutorial = models.BooleanField(default=False)
    achievements = models.ManyToManyField(Achievement, blank=True, related_name='profiles')
    games_played = models.IntegerField(default=0)
    games_won = models.IntegerField(default=0)
    total_time_played = models.IntegerField(default=0)  # seconds
    best_time_easy = models.IntegerField(null=True, blank=True)
    best_time_medium = models.IntegerField(null=True, blank=True)
    best_time_hard = models.IntegerField(null=True, blank=True)
    best_time_expert = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    @property
    def win_rate(self):
        if self.games_played == 0:
            return 0
        return round((self.games_won / self.games_played) * 100, 1)

    @property
    def xp_to_next_level(self):
        return max(0, self.level * 500 - self.xp)

    @property
    def avatar_url(self):
        if self.avatar in self.PRESET_AVATARS:
            return static(f'sudoku/images/{self.avatar}')
        if self.custom_avatar:
            return self.custom_avatar.url
        if self.avatar:
            return f"{settings.MEDIA_URL}{self.avatar}"
        return static('sudoku/images/avatar1.png')

    def award_xp(self, amount):
        self.xp += amount
        while self.xp >= self.level * 500:
            self.xp -= self.level * 500
            self.level += 1
        self.save()

    def award_achievement(self, achievement):
        if not self.achievements.filter(pk=achievement.pk).exists():
            self.achievements.add(achievement)
            self.save()


class DailyChallenge(models.Model):
    date = models.DateField(unique=True)
    difficulty = models.CharField(max_length=10, choices=[
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
        ('expert', 'Expert'),
        ('daily', 'Daily Challenge'),
    ], default='medium')
    title = models.CharField(max_length=120, default='Daily Sudoku Challenge')
    initial_grid = models.CharField(max_length=256)
    solution_grid = models.CharField(max_length=256)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"Daily Challenge {self.date}"


class CustomPuzzle(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
        ('expert', 'Expert'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='custom_puzzles')
    title = models.CharField(max_length=120)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    grid_text = models.CharField(max_length=256)
    solution_text = models.CharField(max_length=256)
    share_code = models.CharField(max_length=16, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.user.username})"

    @property
    def share_url(self):
        return f"/custom/{self.share_code}/"


class SudokuGame(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
        ('expert', 'Expert'),
        ('daily', 'Daily Challenge'),
    ]

    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='games')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    initial_grid = models.CharField(max_length=256)
    current_grid = models.CharField(max_length=256)
    solution_grid = models.CharField(max_length=256)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='in_progress')
    hints_used = models.IntegerField(default=0)
    time_taken = models.IntegerField(default=0)  # seconds
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.difficulty} - {self.status}"

    def mark_completed(self):
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()


class LeaderboardEntry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='leaderboard_entries')
    game = models.ForeignKey(SudokuGame, on_delete=models.CASCADE, related_name='leaderboard_entry')
    difficulty = models.CharField(max_length=10, choices=SudokuGame.DIFFICULTY_CHOICES)
    time_taken = models.IntegerField()
    hints_used = models.IntegerField(default=0)
    score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['time_taken']

    def __str__(self):
        return f"{self.user.username} - {self.difficulty} - {self.time_taken}s"

    def calculate_score(self):
        difficulty_multiplier = {
            'easy': 1,
            'medium': 1.5,
            'hard': 2,
            'expert': 3,
        }
        base_score = 10000
        time_penalty = self.time_taken * 2
        hint_penalty = self.hints_used * 100
        multiplier = difficulty_multiplier.get(self.difficulty, 1)
        score = max(0, int((base_score - time_penalty - hint_penalty) * multiplier))
        return score

    def save(self, *args, **kwargs):
        if not self.score:
            self.score = self.calculate_score()
        super().save(*args, **kwargs)