from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from .sudoku_generator import SudokuGenerator
from .sudoku_solver import SudokuSolver
from .services import SudokuService
from .models import SudokuGame, Profile, LeaderboardEntry, UserAvatar


class SudokuGeneratorTests(TestCase):
    def setUp(self):
        self.generator = SudokuGenerator()

    def test_generate_full_grid_is_valid(self):
        grid = self.generator.generate_full_grid()
        solver = SudokuSolver()
        self.assertTrue(solver.is_valid_board(grid))
        self.assertTrue(solver.is_complete(grid))

    def test_generate_puzzle_difficulty(self):
        for difficulty, expected_removed in [
            ('easy', 35), ('medium', 45), ('hard', 55), ('expert', 60)
        ]:
            puzzle, solution = self.generator.generate_puzzle(difficulty)
            empty_cells = sum(row.count(0) for row in puzzle)
            self.assertEqual(empty_cells, expected_removed)

    def test_grid_string_conversion(self):
        grid = self.generator.generate_full_grid()
        grid_str = self.generator.grid_to_string(grid)
        self.assertEqual(len(grid_str), 81)

        converted_back = self.generator.string_to_grid(grid_str)
        self.assertEqual(grid, converted_back)


class SudokuSolverTests(TestCase):
    def setUp(self):
        self.solver = SudokuSolver()
        self.generator = SudokuGenerator()

    def test_solve_puzzle(self):
        puzzle, solution = self.generator.generate_puzzle('easy')
        solved = self.solver.get_solution(puzzle)
        self.assertEqual(solved, solution)

    def test_is_complete(self):
        full_grid = self.generator.generate_full_grid()
        self.assertTrue(self.solver.is_complete(full_grid))

        full_grid[0][0] = 0
        self.assertFalse(self.solver.is_complete(full_grid))

    def test_find_errors(self):
        puzzle, solution = self.generator.generate_puzzle('easy')
        current = [row[:] for row in solution]
        current[0][0] = current[0][0] % 9 + 1 if current[0][0] != solution[0][0] else (solution[0][0] % 9) + 1

        # Force a mismatch
        original = current[0][0]
        current[0][0] = (original % 9) + 1
        if current[0][0] == solution[0][0]:
            current[0][0] = (current[0][0] % 9) + 1

        errors = self.solver.find_errors(current, solution)
        self.assertIn((0, 0), errors)


@override_settings(SECURE_SSL_REDIRECT=False)
class GameViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        Profile.objects.get_or_create(user=self.user)

    def test_home_view_anonymous(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)

    def test_register_view(self):
        response = self.client.post(reverse('register'), {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_new_game_requires_login(self):
        response = self.client.post(reverse('new_game'), {'difficulty': 'medium'})
        self.assertEqual(response.status_code, 302)  # redirect to login

    def test_new_game_authenticated(self):
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(reverse('new_game'), {'difficulty': 'easy'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(SudokuGame.objects.filter(user=self.user).exists())

    def test_game_view(self):
        self.client.login(username='testuser', password='testpass123')
        service = SudokuService()
        game = service.create_new_game(self.user, 'easy')

        response = self.client.get(reverse('game', args=[game.id]))
        self.assertEqual(response.status_code, 200)

    def test_check_solution_correct(self):
        self.client.login(username='testuser', password='testpass123')
        service = SudokuService()
        game = service.create_new_game(self.user, 'easy')

        generator = SudokuGenerator()
        solution_grid = generator.string_to_grid(game.solution_grid)

        import json
        response = self.client.post(
            reverse('check_solution', args=[game.id]),
            data=json.dumps({'grid': solution_grid, 'time_taken': 60}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['correct'])

    def test_leaderboard_view(self):
        response = self.client.get(reverse('leaderboard'))
        self.assertEqual(response.status_code, 200)

    def test_uploaded_avatar_media_properties(self):
        uploaded = SimpleUploadedFile(
            'avatar.png',
            b'fake-image-content',
            content_type='image/png',
        )
        user_avatar = UserAvatar.objects.create(user=self.user, image=uploaded)
        profile = self.user.profile
        profile.avatar = user_avatar.image.name
        profile.save()

        self.assertTrue(user_avatar.media_url.startswith('/media/user_avatars/'))
        self.assertEqual(profile.avatar_url, user_avatar.media_url)
    def test_user_statistics_include_summary_and_breakdown(self):
        service = SudokuService()
        completed = SudokuGame.objects.create(
            user=self.user,
            difficulty='easy',
            initial_grid='0' * 81,
            current_grid='1' * 81,
            solution_grid='1' * 81,
            status='completed',
            hints_used=2,
            time_taken=120,
        )
        SudokuGame.objects.create(
            user=self.user,
            difficulty='medium',
            initial_grid='0' * 81,
            current_grid='0' * 81,
            solution_grid='1' * 81,
            status='in_progress',
            hints_used=1,
            time_taken=30,
        )
        LeaderboardEntry.objects.create(
            user=self.user,
            game=completed,
            difficulty='easy',
            time_taken=120,
            hints_used=2,
            score=9500,
        )

        stats = service.get_user_statistics(self.user)

        self.assertEqual(stats['summary_stats']['games_played'], 2)
        self.assertEqual(stats['summary_stats']['games_completed'], 1)
        self.assertEqual(stats['summary_stats']['games_in_progress'], 1)
        self.assertEqual(stats['summary_stats']['total_hints'], 3)
        self.assertEqual(stats['summary_stats']['average_time'], 120)
        self.assertEqual(stats['summary_stats']['best_score'], 9500)

        easy_stats = next(item for item in stats['difficulty_stats'] if item['value'] == 'easy')
        self.assertEqual(easy_stats['played'], 1)
        self.assertEqual(easy_stats['completed'], 1)
        self.assertEqual(easy_stats['win_rate'], 100)
        self.assertEqual(easy_stats['best_time'], 120)

    def test_statistics_view_authenticated(self):
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('statistics'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Difficulty Breakdown')
        self.assertContains(response, 'Best Score')
    def test_statistics_requires_login(self):
        response = self.client.get(reverse('statistics'))
        self.assertEqual(response.status_code, 302)