document.addEventListener('DOMContentLoaded', function () {
    const data = window.SUDOKU_DATA;
    const board = document.getElementById('sudokuBoard');
    const numberPad = document.getElementById('numberPad');

    const SIZE = data.gridSize;
    const BOX_ROWS = data.boxRows;
    const BOX_COLS = data.boxCols;

    // Cell size based on grid size
    const CELL_SIZE_MAP = { 4: 70, 6: 58, 9: 43, 12: 34 };
    const CELL_SIZE = CELL_SIZE_MAP[SIZE] || 60;

    let currentGrid = JSON.parse(JSON.stringify(data.currentGrid));
    let noteMode = false;
    let selectedCell = null;
    let gameWon = false;
    let autoCheckedGridSignature = null;
    const completedRows = new Set();
    const completedCols = new Set();
    const undoStack = [];
    const redoStack = [];
    const pencilNotes = Array.from({ length: SIZE }, () =>
        Array.from({ length: SIZE }, () => new Set())
    );

    /** Convert integer (1-12) to display character */
    function valToDisplay(v) {
        if (v === 0) return '';
        if (v <= 9) return String(v);
        return String.fromCharCode(65 + v - 10); // 10->A, 11->B, 12->C
    }

    /** Convert display char or key to number */
    function keyToVal(k) {
        if (k >= '1' && k <= '9') return parseInt(k);
        const upper = k.toUpperCase();
        if (upper >= 'A' && upper <= 'Z') return upper.charCodeAt(0) - 65 + 10;
        return null;
    }

    // Apply board CSS variables
    board.style.setProperty('--cell-size', CELL_SIZE + 'px');
    board.style.gridTemplateColumns = `repeat(${SIZE}, ${CELL_SIZE}px)`;
    board.style.gridTemplateRows = `repeat(${SIZE}, ${CELL_SIZE}px)`;

    function buildBoard() {
        board.innerHTML = '';
        for (let row = 0; row < SIZE; row++) {
            for (let col = 0; col < SIZE; col++) {
                const cell = document.createElement('div');
                cell.classList.add('sudoku-cell');
                cell.dataset.row = row;
                cell.dataset.col = col;

                // Box borders
                if ((col + 1) % BOX_COLS === 0 && col < SIZE - 1) cell.classList.add('box-right');
                if ((row + 1) % BOX_ROWS === 0 && row < SIZE - 1) cell.classList.add('box-bottom');
                if (col === SIZE - 1) cell.classList.add('last-col');
                if (row === SIZE - 1) cell.classList.add('last-row');

                cell.addEventListener('click', () => selectCell(cell));

                if (data.initialGrid[row][col] !== 0) {
                    cell.classList.add('prefilled');
                    cell.textContent = valToDisplay(data.initialGrid[row][col]);
                } else {
                    renderCell(cell, row, col);
                }
                board.appendChild(cell);
            }
        }
    }

    function renderCell(cell, row, col) {
        const value = currentGrid[row][col];
        cell.innerHTML = '';

        if (value !== 0) {
            const span = document.createElement('span');
            span.className = 'cell-number';
            span.textContent = valToDisplay(value);
            cell.appendChild(span);
            cell.classList.remove('has-notes');
        } else if (pencilNotes[row][col].size > 0) {
            cell.classList.add('has-notes');
            const notesGrid = document.createElement('div');
            const noteCols = SIZE <= 4 ? 2 : SIZE <= 6 ? 3 : SIZE <= 9 ? 3 : 4;
            notesGrid.className = 'cell-notes visible';
            notesGrid.style.gridTemplateColumns = `repeat(${noteCols}, 1fr)`;
            for (let n = 1; n <= SIZE; n++) {
                const note = document.createElement('div');
                note.textContent = pencilNotes[row][col].has(n) ? valToDisplay(n) : '';
                notesGrid.appendChild(note);
            }
            cell.appendChild(notesGrid);
        } else {
            cell.classList.remove('has-notes');
            cell.textContent = '';
        }
    }

    function selectCell(cell) {
        if (gameWon) return;
        document.querySelectorAll('.sudoku-cell').forEach(c => {
            c.classList.remove('selected', 'highlight');
        });

        cell.classList.add('selected');
        selectedCell = cell;

        const row = parseInt(cell.dataset.row);
        const col = parseInt(cell.dataset.col);

        document.querySelectorAll('.sudoku-cell').forEach(c => {
            const r = parseInt(c.dataset.row);
            const cc = parseInt(c.dataset.col);
            const sameBox = (Math.floor(r / BOX_ROWS) === Math.floor(row / BOX_ROWS) &&
                             Math.floor(cc / BOX_COLS) === Math.floor(col / BOX_COLS));
            if (r === row || cc === col || sameBox) {
                if (c !== cell) c.classList.add('highlight');
            }
        });

        markConflicts();

        const value = currentGrid[row][col];
        if (value !== 0) {
            highlightMatchingNumbers(value);
            popMatchingNumbers(value);
        } else {
            clearMatchingHighlights();
        }
    }

    function togglePause(paused) {
        const overlay = document.getElementById('pauseOverlay');
        if (!overlay) return;
        if (paused) {
            overlay.classList.remove('hidden');
            if (window.pauseTimer) window.pauseTimer();
        } else {
            overlay.classList.add('hidden');
            if (window.resumeTimer) window.resumeTimer();
        }
    }

    function setCellValue(value) {
        if (!selectedCell || gameWon) return;

        const row = parseInt(selectedCell.dataset.row);
        const col = parseInt(selectedCell.dataset.col);

        if (data.initialGrid[row][col] !== 0) return;
        if (value > SIZE) return; // ignore values beyond grid size

        undoStack.push({
            grid: JSON.parse(JSON.stringify(currentGrid)),
            notes: pencilNotes.map(r => r.map(s => new Set(s)))
        });
        redoStack.length = 0;

        if (noteMode && currentGrid[row][col] === 0) {
            if (value === 0) {
                pencilNotes[row][col].clear();
            } else {
                if (pencilNotes[row][col].has(value)) {
                    pencilNotes[row][col].delete(value);
                } else {
                    pencilNotes[row][col].add(value);
                }
            }
            renderCell(selectedCell, row, col);
        } else {
            currentGrid[row][col] = value;
            pencilNotes[row][col].clear();
            renderCell(selectedCell, row, col);
            selectedCell.classList.remove('error', 'hint');
            if (value !== 0) {
                highlightMatchingNumbers(value);
                popMatchingNumbers(value);
                animateCompletedUnits(row, col);
            } else {
                syncCompletedUnits();
            }
        }

        markConflicts();
        autoCheckIfBoardComplete();

        clearTimeout(window.saveTimeout);
        window.saveTimeout = setTimeout(saveProgress, 500);
    }

    function undoMove() {
        if (undoStack.length === 0) return;
        redoStack.push({
            grid: JSON.parse(JSON.stringify(currentGrid)),
            notes: pencilNotes.map(r => r.map(s => new Set(s)))
        });
        const last = undoStack.pop();
        currentGrid = JSON.parse(JSON.stringify(last.grid));
        for (let r = 0; r < SIZE; r++) {
            for (let c = 0; c < SIZE; c++) {
                pencilNotes[r][c] = new Set(last.notes[r][c]);
            }
        }
        refreshBoard();
        syncCompletedUnits();
    }

    function redoMove() {
        if (redoStack.length === 0) return;
        undoStack.push({
            grid: JSON.parse(JSON.stringify(currentGrid)),
            notes: pencilNotes.map(r => r.map(s => new Set(s)))
        });
        const next = redoStack.pop();
        currentGrid = JSON.parse(JSON.stringify(next.grid));
        for (let r = 0; r < SIZE; r++) {
            for (let c = 0; c < SIZE; c++) {
                pencilNotes[r][c] = new Set(next.notes[r][c]);
            }
        }
        refreshBoard();
        syncCompletedUnits();
    }

    function refreshBoard() {
        document.querySelectorAll('.sudoku-cell').forEach(cell => {
            const row = parseInt(cell.dataset.row, 10);
            const col = parseInt(cell.dataset.col, 10);
            if (data.initialGrid[row][col] === 0) {
                renderCell(cell, row, col);
            }
        });
        markConflicts();
    }

    function clearConflictHighlights() {
        document.querySelectorAll('.sudoku-cell').forEach(c => c.classList.remove('error'));
    }

    function markConflicts() {
        clearConflictHighlights();
        if (!window.sudokuValidation || typeof window.sudokuValidation.findConflicts !== 'function') return;
        const conflicts = window.sudokuValidation.findConflicts(currentGrid, SIZE, BOX_ROWS, BOX_COLS);
        conflicts.forEach(([row, col]) => {
            const cell = board.querySelector(`[data-row="${row}"][data-col="${col}"]`);
            if (cell) cell.classList.add('error');
        });
    }

    function getCell(row, col) {
        return board.querySelector(`[data-row="${row}"][data-col="${col}"]`);
    }

    function clearMatchingHighlights() {
        document.querySelectorAll('.sudoku-cell.same-number-highlight').forEach(cell => {
            cell.classList.remove('same-number-highlight');
        });
    }

    function highlightMatchingNumbers(value) {
        clearMatchingHighlights();
        if (!value) return;

        document.querySelectorAll('.sudoku-cell').forEach(cell => {
            const row = parseInt(cell.dataset.row, 10);
            const col = parseInt(cell.dataset.col, 10);
            if (currentGrid[row][col] === value) {
                cell.classList.add('same-number-highlight');
            }
        });
    }

    function restoreSelectedMatchingNumbers() {
        if (!selectedCell || gameWon) {
            clearMatchingHighlights();
            return;
        }

        const row = parseInt(selectedCell.dataset.row, 10);
        const col = parseInt(selectedCell.dataset.col, 10);
        highlightMatchingNumbers(currentGrid[row][col]);
    }

    function restartAnimation(element, className, delay = 0) {
        if (!element) return;
        element.classList.remove(className);
        element.style.setProperty('--unit-delay', `${delay}ms`);
        void element.offsetWidth;
        element.classList.add(className);
    }

    function popMatchingNumbers(value) {
        if (!value) return;
        document.querySelectorAll('.sudoku-cell').forEach(cell => {
            const row = parseInt(cell.dataset.row, 10);
            const col = parseInt(cell.dataset.col, 10);
            if (currentGrid[row][col] === value) {
                restartAnimation(cell, 'same-number-pop');
            }
        });
    }

    function isRowComplete(row) {
        return currentGrid[row].every(value => value !== 0);
    }

    function isColComplete(col) {
        return currentGrid.every(row => row[col] !== 0);
    }

    function popUnit(type, index) {
        clearMatchingHighlights();

        for (let i = 0; i < SIZE; i++) {
            const cell = type === 'row' ? getCell(index, i) : getCell(i, index);
            restartAnimation(cell, 'unit-complete-pop', i * 35);
        }

        window.clearTimeout(window.restoreUnitHighlightTimeout);
        window.restoreUnitHighlightTimeout = window.setTimeout(restoreSelectedMatchingNumbers, SIZE * 35 + 520);
    }

    function animateCompletedUnits(row, col) {
        const rowKey = String(row);
        const colKey = String(col);

        if (isRowComplete(row)) {
            if (!completedRows.has(rowKey)) {
                completedRows.add(rowKey);
                popUnit('row', row);
            }
        } else {
            completedRows.delete(rowKey);
        }

        if (isColComplete(col)) {
            if (!completedCols.has(colKey)) {
                completedCols.add(colKey);
                popUnit('col', col);
            }
        } else {
            completedCols.delete(colKey);
        }
    }

    function syncCompletedUnits() {
        completedRows.clear();
        completedCols.clear();

        for (let i = 0; i < SIZE; i++) {
            if (isRowComplete(i)) completedRows.add(String(i));
            if (isColComplete(i)) completedCols.add(String(i));
        }
    }
    // Build dynamic number pad
    function buildNumberPad() {
        numberPad.innerHTML = '';
        const maxCols = SIZE <= 6 ? SIZE + 1 : SIZE === 12 ? 7 : 5;
        numberPad.style.gridTemplateColumns = `repeat(${maxCols}, 1fr)`;

        for (let n = 1; n <= SIZE; n++) {
            const btn = document.createElement('button');
            btn.className = 'num-btn';
            btn.dataset.num = n;
            btn.textContent = valToDisplay(n);
            numberPad.appendChild(btn);
        }
        // Erase button
        const erase = document.createElement('button');
        erase.className = 'num-btn erase-btn';
        erase.dataset.num = 0;
        erase.textContent = '⌫';
        numberPad.appendChild(erase);
    }

    numberPad.addEventListener('click', (e) => {
        const btn = e.target.closest('.num-btn');
        if (btn) {
            const num = parseInt(btn.dataset.num);
            if (num !== 0) {
                highlightMatchingNumbers(num);
                restartAnimation(btn, 'num-btn-pop');
            }
            setCellValue(num);
        }
    });

    const notesToggle = document.getElementById('toggleNotesBtn');
    const undoBtn = document.getElementById('undoBtn');
    const redoBtn = document.getElementById('redoBtn');
    const pauseBtn = document.getElementById('pauseBtn');
    const resumeBtn = document.getElementById('resumeBtn');

    if (notesToggle) {
        notesToggle.addEventListener('click', () => {
            noteMode = !noteMode;
            notesToggle.classList.toggle('active', noteMode);
            notesToggle.textContent = noteMode ? '📝 Pencil Mode' : '✏️ Notes';
        });
    }

    if (undoBtn) undoBtn.addEventListener('click', undoMove);
    if (redoBtn) redoBtn.addEventListener('click', redoMove);

    if (pauseBtn) {
        pauseBtn.addEventListener('click', () => {
            togglePause(true);
            pauseBtn.classList.add('hidden');
            resumeBtn.classList.remove('hidden');
        });
    }

    if (resumeBtn) {
        resumeBtn.addEventListener('click', () => {
            togglePause(false);
            resumeBtn.classList.add('hidden');
            pauseBtn.classList.remove('hidden');
        });
    }

    // Keyboard support
    document.addEventListener('keydown', (e) => {
        if (!selectedCell || gameWon) return;

        const v = keyToVal(e.key);
        if (v !== null && v >= 1 && v <= SIZE) {
            setCellValue(v);
        } else if (e.key === 'Backspace' || e.key === 'Delete' || e.key === '0') {
            setCellValue(0);
        } else if (e.key.toLowerCase() === 'z' && (e.metaKey || e.ctrlKey)) {
            undoMove();
            e.preventDefault();
        } else if (e.key.toLowerCase() === 'y' && (e.metaKey || e.ctrlKey)) {
            redoMove();
            e.preventDefault();
        } else if (e.key.startsWith('Arrow')) {
            navigateCell(e.key);
            e.preventDefault();
        }
    });

    function navigateCell(direction) {
        if (!selectedCell) return;
        let row = parseInt(selectedCell.dataset.row);
        let col = parseInt(selectedCell.dataset.col);

        if (direction === 'ArrowUp') row = Math.max(0, row - 1);
        if (direction === 'ArrowDown') row = Math.min(SIZE - 1, row + 1);
        if (direction === 'ArrowLeft') col = Math.max(0, col - 1);
        if (direction === 'ArrowRight') col = Math.min(SIZE - 1, col + 1);

        const newCell = board.querySelector(`[data-row="${row}"][data-col="${col}"]`);
        if (newCell && !newCell.classList.contains('prefilled')) {
            selectCell(newCell);
        }
    }

    function getGridSignature() {
        return currentGrid.map(row => row.join('')).join('|');
    }

    function isBoardComplete() {
        return currentGrid.every(row => row.every(value => value !== 0));
    }

    function autoCheckIfBoardComplete() {
        if (gameWon || !isBoardComplete()) {
            autoCheckedGridSignature = null;
            return;
        }

        const signature = getGridSignature();
        if (signature === autoCheckedGridSignature) return;
        autoCheckedGridSignature = signature;

        window.clearTimeout(window.autoCheckTimeout);
        window.autoCheckTimeout = window.setTimeout(() => {
            const validateBtn = document.getElementById('validateBtn');
            if (validateBtn && !gameWon) validateBtn.click();
        }, 250);
    }
    // Save progress
    function saveProgress() {
        fetch(`/game/${data.gameId}/save/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': data.csrfToken,
            },
            body: JSON.stringify({
                grid: currentGrid,
                time_taken: window.getElapsedTime ? window.getElapsedTime() : 0,
            }),
        });
    }

    // Check solution
    document.getElementById('validateBtn').addEventListener('click', () => {
        fetch(`/game/${data.gameId}/check/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': data.csrfToken,
            },
            body: JSON.stringify({
                grid: currentGrid,
                time_taken: window.getElapsedTime ? window.getElapsedTime() : 0,
            }),
        })
            .then(res => res.json())
            .then(result => {
                document.querySelectorAll('.sudoku-cell').forEach(c => c.classList.remove('error'));

                if (result.complete && result.correct) {
                    handleWin();
                } else if (result.complete && !result.correct) {
                    highlightErrors(result.errors);
                    showModal('errorModal');
                } else {
                    highlightErrors(result.errors);
                    if (result.errors.length === 0) {
                        window.showCustomAlert('No errors so far, but the board is not complete yet.');
                    }
                }
            });
    });

    function highlightErrors(errors) {
        errors.forEach(([row, col]) => {
            const cell = board.querySelector(`[data-row="${row}"][data-col="${col}"]`);
            if (cell) cell.classList.add('error');
        });
    }

    function handleWin() {
        gameWon = true;
        if (window.stopTimer) window.stopTimer();

        const elapsed = window.getElapsedTime ? window.getElapsedTime() : 0;
        const minutes = Math.floor(elapsed / 60);
        const seconds = elapsed % 60;
        document.getElementById('finalTime').textContent =
            `${minutes}:${seconds.toString().padStart(2, '0')}`;
        document.getElementById('finalHints').textContent =
            document.getElementById('hintsCount').textContent;

        showModal('winModal');
    }

    // Reset
    document.getElementById('resetBtn').addEventListener('click', () => {
        window.showCustomConfirm('Are you sure you want to reset this puzzle?').then(confirmed => {
            if (!confirmed) return;

            fetch(`/game/${data.gameId}/reset/`, {
                method: 'POST',
                headers: { 'X-CSRFToken': data.csrfToken },
            })
                .then(res => res.json())
                .then(result => {
                    if (result.success) {
                        currentGrid = result.grid;
                        buildBoard();
                        syncCompletedUnits();
                        autoCheckedGridSignature = null;
                        document.getElementById('hintsCount').textContent = '0';
                        if (window.resetTimer) window.resetTimer();
                        gameWon = false;
                    }
                });
        });
    });

    // Modal close
    document.querySelectorAll('.close-modal').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.modal').forEach(m => m.classList.add('hidden'));
        });
    });

    function showModal(id) {
        document.getElementById(id).classList.remove('hidden');
    }

    // Expose for hints.js
    window.sudokuGame = {
        getCurrentGrid: () => currentGrid,
        setCellAt: (row, col, value) => {
            currentGrid[row][col] = value;
            const cell = board.querySelector(`[data-row="${row}"][data-col="${col}"]`);
            if (cell) {
                cell.textContent = valToDisplay(value);
                cell.classList.add('hint');
                cell.classList.remove('error');
                highlightMatchingNumbers(value);
                popMatchingNumbers(value);
                animateCompletedUnits(row, col);
            }
        },
        getGameId: () => data.gameId,
        getCsrfToken: () => data.csrfToken,
        checkWin: handleWin,
        saveProgress: saveProgress,
        valToDisplay: valToDisplay,
        size: SIZE,
    };

    buildBoard();
    buildNumberPad();
    syncCompletedUnits();
});