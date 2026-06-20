import json
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone

from .models import SudokuGame, Profile, LeaderboardEntry, UserAvatar
from .forms import RegisterForm, NewGameForm, CustomPuzzleForm
from .services import SudokuService
from .sudoku_generator import SudokuGenerator

@login_required
def delete_game(request, game_id):
    game = get_object_or_404(
        SudokuGame,
        id=game_id,
        user=request.user
    )

    game.delete()

    return redirect('home')

sudoku_service = SudokuService()
generator = SudokuGenerator()


def home(request):
    if request.user.is_authenticated:
        profile = sudoku_service.update_daily_streak(request.user)
        active_games = SudokuGame.objects.filter(
            user=request.user,
            status='in_progress'
        ).order_by('-updated_at')[:5]
        context = {
            'profile': profile,
            'active_games': active_games,
            'show_tutorial_cta': not profile.completed_tutorial,
        }
        return render(request, 'sudoku/home.html', context)

    context = {'form': NewGameForm()}
    return render(request, 'sudoku/home.html', context)


@login_required
def dashboard_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    stats = sudoku_service.get_user_statistics(request.user)
    recent_games = stats.get('recent_games', [])
    achievements = stats.get('achievements', [])

    latest_entry = LeaderboardEntry.objects.filter(user=request.user).order_by('-score').first()
    if latest_entry:
        global_rank = LeaderboardEntry.objects.filter(score__gt=latest_entry.score).count() + 1
    else:
        global_rank = '--'

    progress_percent = 0
    xp_goal = profile.level * 500 if profile.level else 500
    if xp_goal:
        progress_percent = min(100, int((profile.xp / xp_goal) * 100))

    milestones = [
        {
            'title': 'Complete Tutorial',
            'description': 'Finish the guided onboarding and learn core solving skills.',
            'complete': profile.completed_tutorial,
        },
        {
            'title': 'First Victory',
            'description': 'Win your first Sudoku puzzle.',
            'complete': profile.games_won >= 1,
        },
        {
            'title': 'Streak Starter',
            'description': 'Play 3 days in a row and keep your streak going.',
            'complete': profile.daily_login_streak >= 3,
        },
        {
            'title': 'Puzzle Pro',
            'description': 'Complete 10 puzzles to level up your skills.',
            'complete': profile.games_won >= 10,
        },
    ]

    context = {
        'profile': profile,
        'recent_games': recent_games,
        'achievements': achievements,
        'global_rank': global_rank,
        'progress_percent': progress_percent,
        'xp_goal': xp_goal,
        'total_score': profile.xp + (profile.games_won * 20) + (profile.games_played * 10),
        'milestones': milestones,
    }
    return render(request, 'sudoku/dashboard.html', context)


def tutorial_view(request):
    profile = None
    if request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
    return render(request, 'sudoku/tutorial.html', {'profile': profile})


def complete_tutorial(request):
    if not request.user.is_authenticated:
        return redirect('login')

    profile, _ = Profile.objects.get_or_create(user=request.user)
    profile.completed_tutorial = True
    profile.save()
    sudoku_service.award_achievement(request.user, 'tutorial_master')
    messages.success(request, 'Tutorial completed! You earned 150 XP and unlocked your first badge.')
    return redirect('learning_path')


def learning_path_view(request):
    profile = None
    earned_slugs = []
    if request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
        earned_slugs = list(profile.achievements.values_list('slug', flat=True))
    return render(request, 'sudoku/learning_path.html', {
        'profile': profile,
        'achievement_definitions': sudoku_service.ACHIEVEMENT_DEFINITIONS,
        'earned_slugs': earned_slugs,
    })

LEARNING_LESSONS = {
    'first-puzzle': {
        'title': 'Your First Sudoku Puzzle',
        'level': 'Beginner',
        'intro': 'Start slowly. A Sudoku puzzle is not about guessing; it is about finding the only number that can fit.',
        'steps': [
            'Pick one empty square and look across its row.',
            'Look down its column and remove numbers that are already used.',
            'Look inside its 3x3 box and remove those numbers too.',
            'If only one number is left, place it. If more than one number is possible, skip it and check another square.',
        ],
        'tips': [
            'Use hints when you are stuck. Hints are part of learning.',
            'Do not rush the timer at first. Accuracy matters more than speed.',
            'After every number, ask: does this row, column, or box repeat anything?',
        ],
        'practice_difficulty': 'easy',
        'practice_label': 'Start Easy Practice',
    },
    'basic-techniques': {
        'title': 'Basic Solving Techniques',
        'level': 'Beginner',
        'intro': 'These are the first techniques every Sudoku player should learn before trying harder puzzles.',
        'steps': [
            'Single candidate: a cell has only one possible number after checking row, column, and box.',
            'Hidden single: a number can go in only one cell inside a row, column, or box.',
            'Scanning: check one number at a time, such as all places where 5 could fit.',
            'Elimination: cross out impossible choices until the answer becomes clear.',
        ],
        'tips': [
            'Write small notes if several numbers are possible.',
            'Finish easy singles before trying advanced logic.',
            'If a move feels like a guess, pause and find the reason first.',
        ],
        'practice_difficulty': 'easy',
        'practice_label': 'Practice These Basics',
    },
    'intermediate-training': {
        'title': 'Intermediate Training',
        'level': 'Growing Player',
        'intro': 'Medium puzzles need more patience. You will use notes and compare several cells together.',
        'steps': [
            'Fill all obvious singles first.',
            'Use notes for cells with two or three possible numbers.',
            'Compare cells in the same row, column, and box to remove impossible numbers.',
            'Check the board often so one mistake does not spread.',
        ],
        'tips': [
            'Medium puzzles may not solve from left to right. Move around the board.',
            'Limited hints are okay. Use one, then study why it works.',
            'Try to beat your own clean solve, not just your fastest time.',
        ],
        'practice_difficulty': 'medium',
        'practice_label': 'Start Medium Training',
    },
    'advanced-strategies': {
        'title': 'Advanced Strategies',
        'level': 'Confident Player',
        'intro': 'Hard puzzles often need patterns. Learn the names, but focus on the simple idea behind each one.',
        'steps': [
            'Naked pair: two cells in a group share the same two notes, so those notes can be removed from other cells in that group.',
            'Pointing pair: notes inside a box all point to one row or column, so that number can be removed from the rest of that row or column.',
            'Box-line reduction: a row or column keeps a number inside one box, so remove it from the other cells in that box.',
            'X-Wing: the same number appears in two matching rows and columns, forming a rectangle that removes other candidates.',
        ],
        'tips': [
            'Advanced moves depend on good notes. Keep notes tidy.',
            'Look for pairs before looking for big patterns.',
            'Hard puzzles reward slow checking more than fast clicking.',
        ],
        'practice_difficulty': 'hard',
        'practice_label': 'Try a Hard Puzzle',
    },
    'master-mode': {
        'title': 'Master Mode',
        'level': 'Challenge',
        'intro': 'Expert puzzles are for practice after you understand the basics. The goal is careful logic, not guessing.',
        'steps': [
            'Start with a full scan of rows, columns, and boxes.',
            'Use notes from the beginning.',
            'Search for singles, pairs, and box-line patterns before placing a number.',
            'If you get stuck, step back and re-check notes instead of guessing.',
        ],
        'tips': [
            'Expert puzzles may take time. That is normal.',
            'One wrong guess can ruin the board, so every move needs a reason.',
            'Use the leaderboard after you can solve cleanly.',
        ],
        'practice_difficulty': 'expert',
        'practice_label': 'Try Expert Practice',
    },
}


def learning_lesson_view(request, slug):
    lesson = LEARNING_LESSONS.get(slug)
    if not lesson:
        messages.error(request, 'Lesson not found.')
        return redirect('learning_path')
    return render(request, 'sudoku/learning_lesson.html', {'lesson': lesson})

def achievements_view(request):
    profile = None
    earned_slugs = []
    if request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
        earned_slugs = list(profile.achievements.values_list('slug', flat=True))
    return render(request, 'sudoku/achievements.html', {
        'profile': profile,
        'achievement_definitions': sudoku_service.ACHIEVEMENT_DEFINITIONS,
        'earned_slugs': earned_slugs,
    })


@login_required
def daily_challenge_view(request):
    today = date.today()
    challenge = sudoku_service.get_or_create_daily_challenge(today)
    if request.method == 'POST':
        game = sudoku_service.create_game_from_puzzle(
            request.user,
            challenge.initial_grid,
            challenge.solution_grid,
            difficulty='daily'
        )
        return redirect('game', game_id=game.id)
    return render(request, 'sudoku/daily_challenge.html', {'challenge': challenge})


@login_required
def custom_puzzle_view(request):
    result = None
    if request.method == 'POST':
        form = CustomPuzzleForm(request.POST)
        if form.is_valid():
            try:
                puzzle = sudoku_service.create_custom_puzzle(
                    request.user,
                    form.cleaned_data['title'],
                    form.cleaned_data['difficulty'],
                    form.cleaned_data['grid'],
                )
                result = puzzle
                messages.success(request, 'Custom puzzle created! Share your puzzle using the link below.')
            except ValueError as exc:
                messages.error(request, str(exc))
        else:
            messages.error(request, 'Please fix the errors in the form.')
    else:
        form = CustomPuzzleForm()

    return render(request, 'sudoku/custom_puzzle.html', {'form': form, 'result': result})


@login_required
def custom_share_view(request, share_code):
    puzzle = sudoku_service.get_custom_puzzle(share_code)
    if not puzzle:
        messages.error(request, 'Puzzle not found.')
        return redirect('home')

    game = sudoku_service.create_game_from_puzzle(
        request.user,
        puzzle.grid_text,
        puzzle.solution_text,
        difficulty=puzzle.difficulty,
    )
    return redirect('game', game_id=game.id)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully! Welcome to Sudoku.')
            return redirect('home')
    else:
        form = RegisterForm()

    return render(request, 'sudoku/register.html', {'form': form})


class SudokuLoginView(LoginView):
    template_name = 'sudoku/login.html'

    def get_success_url(self):
        messages.success(self.request, f'Welcome back, {self.request.user.username}!')
        return '/'


class SudokuLogoutView(LogoutView):
    next_page = 'home'


@login_required
@require_POST
def new_game(request):
    difficulty = request.POST.get('difficulty', 'medium')
    if difficulty not in ['easy', 'medium', 'hard', 'expert']:
        difficulty = 'medium'

    game = sudoku_service.create_new_game(request.user, difficulty)
    return redirect('game', game_id=game.id)


@login_required
def game_view(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)

    size = int(len(game.initial_grid) ** 0.5)
    local_generator = SudokuGenerator(size=size)
    initial_grid = local_generator.string_to_grid(game.initial_grid)
    current_grid = local_generator.string_to_grid(game.current_grid)

    # Box dimensions per size
    box_dims = {3: (1, 3), 6: (2, 3), 9: (3, 3), 12: (3, 4)}
    box_rows, box_cols = box_dims.get(size, (3, 3))

    # Compute remaining hints server-side to avoid template arithmetic
    max_hints_by_difficulty = {
        'easy': None,  # unlimited
        'medium': 10,
        'hard': 6,
        'expert': 3,
    }
    max_h = max_hints_by_difficulty.get(game.difficulty)
    if max_h is None:
        hints_remaining = None
    else:
        hints_remaining = max(0, max_h - (game.hints_used or 0))

    context = {
        'game': game,
        'initial_grid_json': json.dumps(initial_grid),
        'current_grid_json': json.dumps(current_grid),
        'hints_remaining': hints_remaining,
        'grid_size': size,
        'box_rows': box_rows,
        'box_cols': box_cols,
    }
    return render(request, 'sudoku/game.html', context)


@login_required
@require_POST
def save_progress(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)

    try:
        data = json.loads(request.body)
        grid = data.get('grid')
        time_taken = data.get('time_taken', game.time_taken)

        if not grid or len(grid) != 9 or any(len(row) != 9 for row in grid):
            return JsonResponse({'success': False, 'error': 'Invalid grid'}, status=400)

        grid_str = generator.grid_to_string(grid)
        game.current_grid = grid_str
        game.time_taken = time_taken
        game.save()

        return JsonResponse({'success': True})
    except (json.JSONDecodeError, KeyError) as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def check_solution(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)

    try:
        data = json.loads(request.body)
        grid = data.get('grid')
        time_taken = data.get('time_taken', game.time_taken)

        grid_str = generator.grid_to_string(grid)
        game.current_grid = grid_str
        game.time_taken = time_taken
        game.save()

        result = sudoku_service.check_solution(game)
        return JsonResponse({'success': True, **result})
    except (json.JSONDecodeError, KeyError) as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def get_hint(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)
    hint = sudoku_service.get_hint(game)

    # Service may return an error dict when limits are reached
    if isinstance(hint, dict) and hint.get('error') == 'hint_limit_reached':
        remaining = hint.get('remaining', 0)
        max_h = hint.get('max')
        return JsonResponse({
            'success': False,
            'error': f'Hint limit reached for {game.difficulty} (max {max_h})',
            'remaining': remaining,
            'max': max_h,
        })

    if hint:
        return JsonResponse({'success': True, 'hint': hint})

    return JsonResponse({'success': False, 'error': 'No hints available'})


@login_required
@require_POST
def validate_board(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)

    try:
        data = json.loads(request.body)
        grid = data.get('grid')
        grid_str = generator.grid_to_string(grid)
        game.current_grid = grid_str
        game.save()

        errors = sudoku_service.find_current_errors(game)
        return JsonResponse({
            'success': True,
            'errors': [{'row': r, 'col': c} for r, c in errors]
        })
    except (json.JSONDecodeError, KeyError) as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def reset_game(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)
    sudoku_service.reset_game(game)

    initial_grid = generator.string_to_grid(game.initial_grid)
    return JsonResponse({'success': True, 'grid': initial_grid})


def leaderboard_view(request):
    difficulty = request.GET.get('difficulty', None)
    entries = sudoku_service.get_leaderboard(difficulty=difficulty)

    context = {
        'entries': entries,
        'selected_difficulty': difficulty,
        'difficulties': ['easy', 'medium', 'hard', 'expert'],
    }
    return render(request, 'sudoku/leaderboard.html', context)


@login_required
def statistics_view(request):
    stats = sudoku_service.get_user_statistics(request.user)
    context = {**stats}
    return render(request, 'sudoku/statistics.html', context)


@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    user_avatars = request.user.user_avatars.all().order_by('-uploaded_at')

    if request.method == 'POST':
        # Handle custom avatar upload first
        if 'custom_avatar' in request.FILES and request.FILES['custom_avatar']:
            # Create a UserAvatar record
            user_avatar = UserAvatar.objects.create(
                user=request.user,
                image=request.FILES['custom_avatar']
            )
            # Set this as the active avatar
            profile.avatar = user_avatar.image.name
            profile.save()
            messages.success(request, 'Avatar uploaded and set successfully!')
            return redirect('profile')
        
        # Handle preset or existing user avatar selection
        if 'avatar' in request.POST:
            selected_avatar = request.POST['avatar']
            profile.avatar = selected_avatar
            profile.save()
            messages.success(request, 'Avatar updated successfully!')
            return redirect('profile')

    context = {
        'profile': profile,
        'user_avatars': user_avatars,
        'preset_avatars': Profile.PRESET_AVATARS,
    }
    return render(request, 'sudoku/profile.html', context)


@login_required
@require_POST
def abandon_game(request, game_id):
    game = get_object_or_404(SudokuGame, id=game_id, user=request.user)
    game.status = 'abandoned'
    game.save()
    return redirect('home')