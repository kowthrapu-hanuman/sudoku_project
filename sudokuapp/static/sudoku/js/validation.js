document.addEventListener('DOMContentLoaded', function () {
    window.sudokuValidation = {
        isValidDigit: function (value, size) {
            const num = parseInt(value);
            return !isNaN(num) && num >= 0 && num <= (size || 9);
        },

        findConflicts: function (grid, size, boxRows, boxCols) {
            size = size || grid.length;
            boxRows = boxRows || Math.floor(Math.sqrt(size));
            boxCols = boxCols || Math.ceil(size / boxRows);

            const conflicts = [];

            function markConflict(row, col) {
                if (!conflicts.some(([r, c]) => r === row && c === col)) {
                    conflicts.push([row, col]);
                }
            }

            for (let row = 0; row < size; row++) {
                for (let col = 0; col < size; col++) {
                    const value = grid[row][col];
                    if (value === 0) continue;

                    // Check row
                    for (let c = 0; c < size; c++) {
                        if (c !== col && grid[row][c] === value) {
                            markConflict(row, col);
                            break;
                        }
                    }

                    // Check column
                    for (let r = 0; r < size; r++) {
                        if (r !== row && grid[r][col] === value) {
                            markConflict(row, col);
                            break;
                        }
                    }

                    // Check box
                    const boxRow = Math.floor(row / boxRows) * boxRows;
                    const boxCol = Math.floor(col / boxCols) * boxCols;
                    for (let r = boxRow; r < boxRow + boxRows; r++) {
                        for (let c = boxCol; c < boxCol + boxCols; c++) {
                            if ((r !== row || c !== col) && grid[r][c] === value) {
                                markConflict(row, col);
                            }
                        }
                    }
                }
            }

            return conflicts;
        }
    };
});