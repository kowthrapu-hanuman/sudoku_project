import random
import copy


def int_to_char(val):
    if val == 0:
        return '0'
    if 1 <= val <= 9:
        return str(val)
    if 10 <= val <= 35:
        return chr(ord('A') + val - 10)
    raise ValueError(f"Value {val} cannot be converted to a single char.")


def char_to_int(c):
    if c == '0' or c == '.':
        return 0
    if '1' <= c <= '9':
        return int(c)
    if 'A' <= c <= 'Z':
        return ord(c) - ord('A') + 10
    if 'a' <= c <= 'z':
        return ord(c) - ord('a') + 10
    raise ValueError(f"Char {c} cannot be converted to integer.")


class SudokuGenerator:
    """Generates valid Sudoku puzzles using backtracking."""

    def __init__(self, size=9):
        self.size = size
        if size == 3:
            self.box_rows = 1
            self.box_cols = 3
        elif size == 6:
            self.box_rows = 2
            self.box_cols = 3
        elif size == 12:
            self.box_rows = 3
            self.box_cols = 4
        else:  # default 9x9 or general perfect square
            self.box_rows = int(size ** 0.5)
            self.box_cols = self.box_rows

    def _is_valid(self, grid, row, col, num):
        # Check row
        if num in grid[row]:
            return False
        # Check column
        if num in [grid[r][col] for r in range(self.size)]:
            return False
        # Check box
        box_row = (row // self.box_rows) * self.box_rows
        box_col = (col // self.box_cols) * self.box_cols
        for r in range(box_row, box_row + self.box_rows):
            for c in range(box_col, box_col + self.box_cols):
                if grid[r][c] == num:
                    return False
        return True

    def _fill_grid(self, grid):
        for row in range(self.size):
            for col in range(self.size):
                if grid[row][col] == 0:
                    nums = list(range(1, self.size + 1))
                    random.shuffle(nums)
                    for num in nums:
                        if self._is_valid(grid, row, col, num):
                            grid[row][col] = num
                            if self._fill_grid(grid):
                                return True
                            grid[row][col] = 0
                    return False
        return True

    def generate_full_grid(self):
        grid = [[0] * self.size for _ in range(self.size)]
        self._fill_grid(grid)
        return grid

    def generate_puzzle(self, difficulty='medium'):
        """
        Generates a puzzle and its solution.
        difficulty: 'easy', 'medium', 'hard', 'expert'
        Returns (puzzle_grid, solution_grid)
        """
        difficulty_map = {
            3: {
                'easy': 3,
                'medium': 4,
                'hard': 5,
                'expert': 6,
            },
            6: {
                'easy': 14,
                'medium': 17,
                'hard': 20,
                'expert': 22,
            },
            9: {
                'easy': 35,
                'medium': 45,
                'hard': 55,
                'expert': 60,
            },
            12: {
                'easy': 60,
                'medium': 72,
                'hard': 84,
                'expert': 96,
            }
        }
        size_map = difficulty_map.get(self.size, difficulty_map[9])
        cells_to_remove = size_map.get(difficulty, 45)

        solution = self.generate_full_grid()
        puzzle = copy.deepcopy(solution)

        cells = [(r, c) for r in range(self.size) for c in range(self.size)]
        random.shuffle(cells)

        removed = 0
        for (row, col) in cells:
            if removed >= cells_to_remove:
                break
            puzzle[row][col] = 0
            removed += 1

        return puzzle, solution

    @staticmethod
    def grid_to_string(grid):
        return ''.join(int_to_char(cell) for row in grid for cell in row)

    @staticmethod
    def string_to_grid(s, size=None):
        if size is None:
            size = int(len(s) ** 0.5)
        return [[char_to_int(s[r * size + c]) for c in range(size)] for r in range(size)]