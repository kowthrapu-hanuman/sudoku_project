import copy


class SudokuSolver:
    """Solves and validates Sudoku puzzles."""

    def __init__(self, size=9):
        self.size = size
        if size == 4:
            self.box_rows = 2
            self.box_cols = 2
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
        if num in grid[row]:
            return False
        if num in [grid[r][col] for r in range(self.size)]:
            return False
        box_row = (row // self.box_rows) * self.box_rows
        box_col = (col // self.box_cols) * self.box_cols
        for r in range(box_row, box_row + self.box_rows):
            for c in range(box_col, box_col + self.box_cols):
                if grid[r][c] == num:
                    return False
        return True

    def solve(self, grid):
        """Solves the grid in-place using backtracking. Returns True if solved."""
        for row in range(self.size):
            for col in range(self.size):
                if grid[row][col] == 0:
                    for num in range(1, self.size + 1):
                        if self._is_valid(grid, row, col, num):
                            grid[row][col] = num
                            if self.solve(grid):
                                return True
                            grid[row][col] = 0
                    return False
        return True

    def get_solution(self, puzzle):
        grid_copy = copy.deepcopy(puzzle)
        self.solve(grid_copy)
        return grid_copy

    def is_complete(self, grid):
        """Checks if grid is fully filled with no zeros."""
        for row in grid:
            if 0 in row:
                return False
        return True

    def is_valid_board(self, grid):
        """Checks if the current state of the board has no conflicts (ignoring zeros)."""
        for row in range(self.size):
            for col in range(self.size):
                num = grid[row][col]
                if num == 0:
                    continue
                # Temporarily remove and check
                grid[row][col] = 0
                valid = self._is_valid(grid, row, col, num)
                grid[row][col] = num
                if not valid:
                    return False
        return True

    def is_solved_correctly(self, grid, solution):
        """Compares current grid against the known solution."""
        return grid == solution

    def get_hint(self, current_grid, solution_grid):
        """Returns (row, col, value) for the first empty cell, taken from solution."""
        for row in range(self.size):
            for col in range(self.size):
                if current_grid[row][col] == 0:
                    return row, col, solution_grid[row][col]
        return None

    def find_errors(self, grid, solution):
        """Returns list of (row, col) where filled cells don't match the solution."""
        errors = []
        for row in range(self.size):
            for col in range(self.size):
                if grid[row][col] != 0 and grid[row][col] != solution[row][col]:
                    errors.append((row, col))
        return errors