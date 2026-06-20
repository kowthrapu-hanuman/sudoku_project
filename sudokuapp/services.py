import secrets
from datetime import timedelta
from django.utils import timezone
from .models import SudokuGame, LeaderboardEntry, Profile, DailyChallenge, CustomPuzzle, Achievement
from .sudoku_generator import SudokuGenerator
from .sudoku_solver import SudokuSolver


class SudokuService:
    """Business logic layer for sudoku game operations."""

    ACHIEVEMENT_DEFINITIONS = [
        {
            'slug': 'tutorial_master',
            'title': 'Tutorial Master',
            'description': 'Completed the beginner tutorial and mastered the rules.',
            'icon': '🧠',
            'xp_reward': 150,
        },
        {
            'slug': 'first_win',
            'title': 'First Victory',
            'description': 'Solve your first Sudoku puzzle.',
            'icon': '🏅',
            'xp_reward': 100,
        },
        {
            'slug': 'puzzle_apprentice',
            'title': 'Puzzle Apprentice',
            'description': 'Complete 5 Sudoku puzzles to unlock beginner confidence.',
            'icon': '🌟',
            'xp_reward': 175,
        },
        {
            'slug': 'logic_wizard',
            'title': 'Logic Wizard',
            'description': 'Solve 10 puzzles and level up your reasoning skills.',
            'icon': '🪄',
            'xp_reward': 250,
        },
        {
            'slug': 'daily_challenger',
            'title': 'Daily Challenger',
            'description': 'Complete a daily challenge and keep your streak going.',
            'icon': '📅',
            'xp_reward': 120,
        },
        {
            'slug': 'streak_starter',
            'title': 'Streak Starter',
            'description': 'Play Sudoku three days in a row and maintain momentum.',
            'icon': '🔥',
            'xp_reward': 180,
        },
        {
            'slug': 'expert_solver',
            'title': 'Expert Solver',
            'description': 'Solve a hard or expert Sudoku puzzle.',
            'icon': '💎',
            'xp_reward': 300,
        },
        {
            'slug': 'puzzle_creator',
            'title': 'Puzzle Creator',
            'description': 'Share a custom puzzle with the community.',
            'icon': '✏️',
            'xp_reward': 100,
        },
    ]

    def __init__(self):
        self.generator = SudokuGenerator()
        self.solver = SudokuSolver()

    def ensure_achievements(self):
        for achievement_data in self.ACHIEVEMENT_DEFINITIONS:
            Achievement.objects.get_or_create(
                slug=achievement_data['slug'],
                defaults={
                    'title': achievement_data['title'],
                    'description': achievement_data['description'],
                    'icon': achievement_data['icon'],
                    'xp_reward': achievement_data['xp_reward'],
                }
            )

    def get_achievement(self, slug):
        self.ensure_achievements()
        return Achievement.objects.filter(slug=slug).first()

    def award_achievement(self, user, slug):
        achievement = self.get_achievement(slug)
        if not achievement:
            return False

        profile, _ = Profile.objects.get_or_create(user=user)
        if profile.achievements.filter(pk=achievement.pk).exists():
            return False

        profile.achievements.add(achievement)
        profile.award_xp(achievement.xp_reward)
        return True

    DIFFICULTY_SIZES = {
        'easy': 3,
        'medium': 6,
        'hard': 9,
        'expert': 12,
        'daily': 9,
    }

    def create_new_game(self, user, difficulty='medium'):
        size = self.DIFFICULTY_SIZES.get(difficulty, 9)
        generator = SudokuGenerator(size=size)
        puzzle, solution = generator.generate_puzzle(difficulty)
        puzzle_str = generator.grid_to_string(puzzle)
        solution_str = generator.grid_to_string(solution)

        game = SudokuGame.objects.create(
            user=user,
            difficulty=difficulty,
            initial_grid=puzzle_str,
            current_grid=puzzle_str,
            solution_grid=solution_str,
            status='in_progress',
        )

        profile, _ = Profile.objects.get_or_create(user=user)
        profile.games_played += 1
        profile.save()

        return game

    def create_game_from_puzzle(self, user, initial_grid, solution_grid, difficulty='daily'):
        game = SudokuGame.objects.create(
            user=user,
            difficulty=difficulty,
            initial_grid=initial_grid,
            current_grid=initial_grid,
            solution_grid=solution_grid,
            status='in_progress',
        )

        profile, _ = Profile.objects.get_or_create(user=user)
        profile.games_played += 1
        profile.save()
        return game

    def get_or_create_daily_challenge(self, challenge_date):
        challenge, created = DailyChallenge.objects.get_or_create(
            date=challenge_date,
            defaults=self._build_daily_defaults()
        )
        return challenge

    def _build_daily_defaults(self):
        generator = SudokuGenerator(size=9)
        puzzle, solution = generator.generate_puzzle('hard')
        return {
            'difficulty': 'daily',
            'title': 'Daily Sudoku Challenge',
            'initial_grid': generator.grid_to_string(puzzle),
            'solution_grid': generator.grid_to_string(solution),
        }

    def create_custom_puzzle(self, user, title, difficulty, grid_text):
        if len(grid_text) != 81 or not all(ch.isdigit() for ch in grid_text):
            raise ValueError('Grid must contain exactly 81 digits.')

        solution = self.generator.string_to_grid(grid_text)
        if not self.solver.is_valid_board(solution):
            raise ValueError('Custom puzzle contains invalid placements.')

        solved = self.solver.get_solution(self.generator.string_to_grid(grid_text))
        share_code = self._generate_share_code()

        puzzle = CustomPuzzle.objects.create(
            user=user,
            title=title,
            difficulty=difficulty,
            grid_text=grid_text,
            solution_text=self.generator.grid_to_string(solved),
            share_code=share_code,
        )

        self.award_achievement(user, 'puzzle_creator')
        return puzzle

    def get_custom_puzzle(self, share_code):
        return CustomPuzzle.objects.filter(share_code=share_code).first()

    def _generate_share_code(self):
        for _ in range(5):
            code = secrets.token_urlsafe(8).replace('-', '').replace('_', '')[:12]
            if not CustomPuzzle.objects.filter(share_code=code).exists():
                return code
        raise RuntimeError('Unable to generate unique share code.')

    def get_user_statistics(self, user):
        profile, _ = Profile.objects.get_or_create(user=user)
        user_games = SudokuGame.objects.filter(user=user)
        completed_games = user_games.filter(status='completed')
        leaderboard_entries = LeaderboardEntry.objects.filter(user=user)
        recent_games = user_games.order_by('-created_at')[:10]
        achievements = profile.achievements.all()

        games_played = user_games.count()
        games_completed = completed_games.count()
        games_in_progress = user_games.filter(status='in_progress').count()
        games_abandoned = user_games.filter(status='abandoned').count()
        total_hints = sum(game.hints_used for game in user_games)
        total_completed_time = sum(game.time_taken for game in completed_games)
        average_time = round(total_completed_time / games_completed) if games_completed else 0
        best_score = leaderboard_entries.order_by('-score').first()

        difficulty_stats = []
        for value, label in SudokuGame.DIFFICULTY_CHOICES:
            games_for_difficulty = user_games.filter(difficulty=value)
            completed_for_difficulty = games_for_difficulty.filter(status='completed')
            played_count = games_for_difficulty.count()
            completed_count = completed_for_difficulty.count()
            best_game = completed_for_difficulty.order_by('time_taken').first()
            difficulty_stats.append({
                'value': value,
                'label': label,
                'played': played_count,
                'completed': completed_count,
                'win_rate': round((completed_count / played_count) * 100, 1) if played_count else 0,
                'best_time': best_game.time_taken if best_game else None,
            })

        return {
            'profile': profile,
            'recent_games': recent_games,
            'achievements': achievements,
            'summary_stats': {
                'games_played': games_played,
                'games_completed': games_completed,
                'games_in_progress': games_in_progress,
                'games_abandoned': games_abandoned,
                'average_time': average_time,
                'total_hints': total_hints,
                'best_score': best_score.score if best_score else 0,
            },
            'difficulty_stats': difficulty_stats,
        }

    def update_daily_streak(self, user):
        profile, _ = Profile.objects.get_or_create(user=user)
        today = timezone.localdate()

        if profile.last_login_date == today:
            return profile

        if profile.last_login_date == today - timedelta(days=1):
            profile.daily_login_streak += 1
        else:
            profile.daily_login_streak = 1

        profile.last_login_date = today
        profile.save()

        if profile.daily_login_streak == 3:
            self.ensure_achievements()
            self.award_achievement(user, 'streak_starter')

        return profile

    def _get_game_size(self, game):
        return int(len(game.initial_grid) ** 0.5)

    def check_solution(self, game):
        size = self._get_game_size(game)
        generator = SudokuGenerator(size=size)
        solver = SudokuSolver(size=size)
        current_grid = generator.string_to_grid(game.current_grid, size=size)
        solution_grid = generator.string_to_grid(game.solution_grid, size=size)

        if not solver.is_complete(current_grid):
            return {'complete': False, 'correct': False, 'errors': []}

        errors = solver.find_errors(current_grid, solution_grid)
        is_correct = len(errors) == 0

        if is_correct:
            self._handle_win(game)

        return {
            'complete': True,
            'correct': is_correct,
            'errors': errors,
        }

    def _handle_win(self, game):
        game.mark_completed()

        profile, _ = Profile.objects.get_or_create(user=game.user)
        profile.games_won += 1
        profile.total_time_played += game.time_taken

        # Update best times
        field_map = {
            'easy': 'best_time_easy',
            'medium': 'best_time_medium',
            'hard': 'best_time_hard',
            'expert': 'best_time_expert',
        }
        field = field_map.get(game.difficulty)
        if field:
            current_best = getattr(profile, field)
            if current_best is None or game.time_taken < current_best:
                setattr(profile, field, game.time_taken)

        self.ensure_achievements()

        if profile.games_won == 1:
            self.award_achievement(game.user, 'first_win')
        elif profile.games_won == 5:
            self.award_achievement(game.user, 'puzzle_apprentice')
        elif profile.games_won == 10:
            self.award_achievement(game.user, 'logic_wizard')

        if game.difficulty in ['hard', 'expert']:
            self.award_achievement(game.user, 'expert_solver')

        if game.difficulty == 'daily':
            self.award_achievement(game.user, 'daily_challenger')

        profile.save()

        # Create leaderboard entry
        entry = LeaderboardEntry(
            user=game.user,
            game=game,
            difficulty=game.difficulty,
            time_taken=game.time_taken,
            hints_used=game.hints_used,
        )
        entry.score = entry.calculate_score()
        entry.save()

    def get_hint(self, game):
        # Hint limits per difficulty
        limits = {
            'easy': None,      # unlimited
            'medium': 10,
            'hard': 6,
            'expert': 3,
        }

        max_hints = limits.get(game.difficulty)
        # If there's a numeric limit and user has reached it, return an error dict
        if isinstance(max_hints, int) and game.hints_used >= max_hints:
            remaining = 0
            return {'error': 'hint_limit_reached', 'remaining': remaining, 'max': max_hints}

        size = self._get_game_size(game)
        generator = SudokuGenerator(size=size)
        solver = SudokuSolver(size=size)

        current_grid = generator.string_to_grid(game.current_grid, size=size)
        solution_grid = generator.string_to_grid(game.solution_grid, size=size)

        hint = solver.get_hint(current_grid, solution_grid)
        if hint:
            row, col, value = hint
            current_grid[row][col] = value
            game.current_grid = generator.grid_to_string(current_grid)
            game.hints_used += 1
            game.save()

            # Compute remaining (None for unlimited)
            remaining = None
            if isinstance(max_hints, int):
                remaining = max_hints - game.hints_used

            return {
                'row': row,
                'col': col,
                'value': value,
                'hints_used': game.hints_used,
                'remaining': remaining,
                'max': max_hints,
            }

        return None

    def validate_board(self, game):
        size = self._get_game_size(game)
        generator = SudokuGenerator(size=size)
        solver = SudokuSolver(size=size)
        current_grid = generator.string_to_grid(game.current_grid, size=size)
        return solver.is_valid_board(current_grid)

    def find_current_errors(self, game):
        size = self._get_game_size(game)
        generator = SudokuGenerator(size=size)
        solver = SudokuSolver(size=size)
        current_grid = generator.string_to_grid(game.current_grid, size=size)
        solution_grid = generator.string_to_grid(game.solution_grid, size=size)
        return solver.find_errors(current_grid, solution_grid)

    def reset_game(self, game):
        game.current_grid = game.initial_grid
        game.hints_used = 0
        game.time_taken = 0
        game.status = 'in_progress'
        game.save()
        return game

    def get_leaderboard(self, difficulty=None, limit=20):
        qs = LeaderboardEntry.objects.select_related('user').order_by('-score')
        if difficulty:
            qs = qs.filter(difficulty=difficulty)
        return qs[:limit]