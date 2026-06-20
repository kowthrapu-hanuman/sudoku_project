document.addEventListener('DOMContentLoaded', function () {
    const hintBtn = document.getElementById('hintBtn');
    if (!hintBtn) return;

    hintBtn.addEventListener('click', () => {
        const game = window.sudokuGame;
        if (!game) return;

        const gameId = game.getGameId();
        const csrfToken = game.getCsrfToken();
        const v2d = game.valToDisplay || (v => String(v));

        fetch(`/game/${gameId}/hint/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrfToken },
        })
            .then(res => res.json())
            .then(result => {
                if (result.success) {
                    const { row, col, value, hints_used, remaining } = result.hint;
                    game.setCellAt(row, col, value);
                    const countEl = document.getElementById('hintsCount');
                    if (countEl) countEl.textContent = hints_used;

                    showToast('Hint', `Placed ${v2d(value)} at row ${row + 1}, col ${col + 1}`);

                    const remainingEl = document.getElementById('hintsRemaining');
                    if (remainingEl && typeof remaining !== 'undefined' && remaining !== null) {
                        remainingEl.textContent = remaining;
                    }
                    if (typeof remaining !== 'undefined' && remaining !== null && remaining <= 0) {
                        hintBtn.disabled = true;
                        hintBtn.classList.add('disabled');
                    }

                    // Check if board is now complete
                    const grid = game.getCurrentGrid();
                    const isComplete = grid.every(row => row.every(cell => cell !== 0));
                    if (isComplete) {
                        const validateBtn = document.getElementById('validateBtn');
                        if (validateBtn) validateBtn.click();
                    }
                } else {
                    const msg = result.error || 'No hints available.';
                    showToast('Hint', msg);
                    if (result.remaining !== undefined && result.remaining !== null && result.remaining <= 0) {
                        hintBtn.disabled = true;
                        hintBtn.classList.add('disabled');
                    }
                }
            });
    });

    // Initialize disabled state based on remaining hints shown in template
    const initialRemainingEl = document.getElementById('hintsRemaining');
    if (initialRemainingEl) {
        const val = initialRemainingEl.textContent.trim();
        if (val !== '∞' && val !== '-' && val !== '') {
            const n = parseInt(val, 10);
            if (!isNaN(n) && n <= 0) {
                hintBtn.disabled = true;
                hintBtn.classList.add('disabled');
            }
        }
    }

    function showToast(title, body) {
        const t = document.createElement('div');
        t.className = 'toast';
        t.innerHTML = `<div class="toast-content"><div class="toast-title">${title}</div><div class="toast-body">${body}</div></div>`;
        document.body.appendChild(t);
        setTimeout(() => {
            t.style.opacity = '0';
            t.style.transform = 'translateY(8px)';
        }, 2200);
        setTimeout(() => t.remove(), 2600);
    }
});