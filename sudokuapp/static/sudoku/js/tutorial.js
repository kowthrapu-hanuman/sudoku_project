document.addEventListener('DOMContentLoaded', () => {

    const board = document.getElementById('tutorialBoard');
    const instruction = document.getElementById('tutorialInstruction');
    const stepLabel = document.getElementById('tutorialStepLabel');
    const modeLabel = document.getElementById('tutorialModeLabel');
    const badges = document.getElementById('tutorialBadges');
    const stepsList = document.getElementById('tutorialStepsList');
    const pad = document.getElementById('tutorialPad');
    const prevBtn = document.getElementById('tutorialPrevBtn');
    const nextBtn = document.getElementById('tutorialNextBtn');
    const progressBar = document.getElementById('tutorialProgress');

    const tutorialSteps = [
        {
            title: "Welcome to Sudoku",
            text: "Sudoku is a logic puzzle. Fill every empty cell with numbers 1-9.",
            hint: ["Let's learn Sudoku step by step."],
            highlight: []
        },
        {
            title: "Rows",
            text: "Each row must contain numbers 1-9 exactly once.",
            hint: ["No number can repeat in a row."],
            highlight: [{ type: "row", index: 4 }]
        },
        {
            title: "Columns",
            text: "Each column must contain numbers 1-9 exactly once.",
            hint: ["No number can repeat in a column."],
            highlight: [{ type: "col", index: 4 }]
        },
        {
            title: "3×3 Boxes",
            text: "Each 3×3 box must contain numbers 1-9 exactly once.",
            hint: ["Boxes are separated by thick borders."],
            highlight: [{ type: "box", row: 3, col: 3 }]
        },
        {
            title: "Find Missing Numbers",
            text: "Look at the highlighted row and find the missing number.",
            hint: ["Use elimination logic."],
            highlight: [{ type: "row", index: 4 }]
        },
        {
            title: "Practice Move",
            text: "Place number 3 in the highlighted cell.",
            hint: ["Click number 3 below."],
            highlight: [{ type: "cell", row: 4, col: 4 }],
            action: { row: 4, col: 4, value: 3 }
        },
        {
            title: "Avoid Mistakes",
            text: "Wrong numbers create conflicts in rows, columns or boxes.",
            hint: ["Think before placing a number."],
            highlight: [{ type: "cell", row: 4, col: 4 }]
        },
        {
            title: "Use Notes",
            text: "Notes help you track possible values.",
            hint: ["Advanced players use notes frequently."],
            highlight: []
        },
        {
            title: "Congratulations",
            text: "You are ready to start solving Sudoku puzzles.",
            hint: ["Beginner mode is now waiting for you."],
            highlight: []
        }
    ];

    let currentStep = 0;

    const grid = [
        [5,3,0,0,7,0,0,0,0],
        [6,0,0,1,9,5,0,0,0],
        [0,9,8,0,0,0,0,6,0],
        [8,0,0,0,6,0,0,0,3],
        [4,0,0,8,0,0,0,0,1],
        [7,0,0,0,2,0,0,0,6],
        [0,6,0,0,0,0,2,8,0],
        [0,0,0,4,1,9,0,0,5],
        [0,0,0,0,8,0,0,7,9]
    ];

    function buildBoard() {

        board.innerHTML = '';

        for (let row = 0; row < 9; row++) {

            for (let col = 0; col < 9; col++) {

                const cell = document.createElement('div');

                cell.className = 'tutorial-cell';
                cell.dataset.row = row;
                cell.dataset.col = col;

                if (grid[row][col] !== 0) {
                    cell.textContent = grid[row][col];
                    cell.classList.add('fixed');
                }

                board.appendChild(cell);
            }
        }
    }

    function renderSteps() {

        stepsList.innerHTML = tutorialSteps.map((step, index) => `
            <li class="lesson-step ${index === currentStep ? 'active' : ''}">
                ${index + 1}. ${step.title}
            </li>
        `).join('');
    }

    function renderHints(step) {

        badges.innerHTML = '';

        step.hint.forEach(text => {

            const badge = document.createElement('div');

            badge.className = 'hint-badge';
            badge.textContent = text;

            badges.appendChild(badge);
        });
    }

    function clearHighlights() {

        document.querySelectorAll('.tutorial-cell').forEach(cell => {
            cell.classList.remove('highlight', 'selected', 'invalid', 'success');
            cell.style.transform = 'scale(1)';
        });
    }

    function applyHighlights(step) {
        clearHighlights();
        if (!step.highlight) return;

        step.highlight.forEach(item => {
            if (item.type === 'row') {
                document.querySelectorAll(`.tutorial-cell[data-row="${item.index}"]`)
                    .forEach(c => c.classList.add('highlight'));
            } else if (item.type === 'col') {
                document.querySelectorAll(`.tutorial-cell[data-col="${item.index}"]`)
                    .forEach(c => c.classList.add('highlight'));
            } else if (item.type === 'box') {
                const startRow = Math.floor(item.row / 3) * 3;
                const startCol = Math.floor(item.col / 3) * 3;
                for (let r = startRow; r < startRow + 3; r++) {
                    for (let c = startCol; c < startCol + 3; c++) {
                        const cell = document.querySelector(`.tutorial-cell[data-row="${r}"][data-col="${c}"]`);
                        if (cell) cell.classList.add('highlight');
                    }
                }
            } else if (item.type === 'cell') {
                const cell = document.querySelector(`.tutorial-cell[data-row="${item.row}"][data-col="${item.col}"]`);
                if (cell) cell.classList.add('selected');
            }
        });
    }

    function renderPad() {

        pad.innerHTML = '';

        for (let i = 1; i <= 9; i++) {

            const btn = document.createElement('button');

            btn.className = 'btn btn-secondary num-btn';
            btn.textContent = i;

            btn.addEventListener('click', () => {
                handleNumber(i);
            });

            pad.appendChild(btn);
        }
    }

    function handleNumber(number) {

        const step = tutorialSteps[currentStep];

        if (!step.action) return;

        const target = document.querySelector(
            `.tutorial-cell[data-row="${step.action.row}"][data-col="${step.action.col}"]`
        );

        if (!target) return;

        target.textContent = number;

        if (number === step.action.value) {
            target.classList.remove('invalid');
            target.classList.add('success');
            // Small visual feedback for correct entry
            target.style.transform = 'scale(1.1)';

            setTimeout(() => {
                nextStep();
            }, 700);

        } else {

            target.classList.add('invalid');
        }
    }

    function updateProgress() {

        const progress =
            ((currentStep + 1) / tutorialSteps.length) * 100;

        progressBar.style.width = progress + '%';
    }

    function showStep() {

        const step = tutorialSteps[currentStep];

        stepLabel.textContent =
            `Step ${currentStep + 1}`;

        modeLabel.textContent =
            step.title;

        instruction.textContent =
            step.text;

        renderHints(step);
        renderSteps();
        applyHighlights(step);
        updateProgress();

        prevBtn.disabled =
            currentStep === 0;

        nextBtn.textContent =
            currentStep === tutorialSteps.length - 1
                ? 'Finish'
                : 'Next →';
    }

    function nextStep() {

        if (currentStep < tutorialSteps.length - 1) {

            currentStep++;
            showStep(); // showStep already calls applyHighlights which clears previous highlights

        } else {
            // This is the last step, trigger confetti before redirecting
            triggerConfetti();
            // Redirect after a short delay to allow confetti to show
            setTimeout(() => {
                window.location.href = '/tutorial/complete/';
            }, 1500); // 1.5 seconds delay
        }
    }

    function triggerConfetti() {
        // This function assumes the 'canvas-confetti' library is loaded.
        // If not, it will gracefully do nothing.
        if (typeof confetti === 'function') {
            confetti({
                particleCount: 100,
                spread: 70,
                origin: { y: 0.6 },
                colors: ['#6366f1', '#8b5cf6', '#ec4899', '#06b6d4'] // Using colors from your CSS variables
            });
            confetti({
                particleCount: 75,
                spread: 80,
                origin: { y: 0.7, x: 0.2 },
                colors: ['#6366f1', '#8b5cf6', '#ec4899', '#06b6d4']
            });
            confetti({
                particleCount: 75,
                spread: 80,
                origin: { y: 0.7, x: 0.8 },
                colors: ['#6366f1', '#8b5cf6', '#ec4899', '#06b6d4']
            });
        } else {
            console.warn("Confetti library (e.g., canvas-confetti) not loaded. Confetti effect will not play.");
        }
    }

    function prevStep() {

        if (currentStep > 0) {

            currentStep--;
            showStep();
        }
    }

    nextBtn.addEventListener('click', nextStep);
    prevBtn.addEventListener('click', prevStep);

    buildBoard();
    renderPad();
    showStep();

});