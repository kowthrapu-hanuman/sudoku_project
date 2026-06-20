(function () {
    let startTime = 0;
    let elapsedBeforeStart = 0;
    let timerInterval = null;
    let running = false;

    function formatTime(totalSeconds) {
        const minutes = Math.floor(totalSeconds / 60);
        const seconds = totalSeconds % 60;
        return `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }

    function updateDisplay() {
        const elapsed = getElapsedTime();
        const timerEl = document.getElementById('timer');
        if (timerEl) timerEl.textContent = formatTime(elapsed);
    }

    function getElapsedTime() {
        if (!running) return elapsedBeforeStart;
        return elapsedBeforeStart + Math.floor((Date.now() - startTime) / 1000);
    }

    function startTimer() {
        if (running) return;
        startTime = Date.now();
        running = true;
        timerInterval = setInterval(updateDisplay, 1000);
    }

    function stopTimer() {
        if (!running) return;
        elapsedBeforeStart = getElapsedTime();
        running = false;
        clearInterval(timerInterval);
    }

    function resetTimer() {
        stopTimer();
        elapsedBeforeStart = 0;
        updateDisplay();
        startTimer();
    }

    document.addEventListener('DOMContentLoaded', function () {
        const data = window.SUDOKU_DATA;
        elapsedBeforeStart = data && data.timeTaken ? data.timeTaken : 0;
        updateDisplay();
        startTimer();

        // Save time periodically and on unload
        setInterval(() => {
            if (window.sudokuGame) window.sudokuGame.saveProgress();
        }, 30000);

        window.addEventListener('beforeunload', () => {
            if (window.sudokuGame) window.sudokuGame.saveProgress();
        });
    });

    window.getElapsedTime = getElapsedTime;
    window.stopTimer = stopTimer;
    window.resetTimer = resetTimer;
    window.startTimer = startTimer;
    window.pauseTimer = stopTimer;
    window.resumeTimer = startTimer;
})();