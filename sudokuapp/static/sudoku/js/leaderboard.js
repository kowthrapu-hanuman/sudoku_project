document.addEventListener('DOMContentLoaded', function () {
    const table = document.getElementById('leaderboardTable');
    if (!table) return;

    const headers = table.querySelectorAll('th');
    const tbody = table.querySelector('tbody');

    headers.forEach((header, index) => {
        header.style.cursor = 'pointer';
        header.addEventListener('click', () => sortTable(index));
    });

    let sortDirection = {};

    function sortTable(columnIndex) {
        const rows = Array.from(tbody.querySelectorAll('tr'));
        if (rows.length <= 1) return;

        const direction = sortDirection[columnIndex] === 'asc' ? 'desc' : 'asc';
        sortDirection = { [columnIndex]: direction };

        rows.sort((a, b) => {
            const aCell = a.children[columnIndex];
            const bCell = b.children[columnIndex];
            if (!aCell || !bCell) return 0;

            let aText = aCell.textContent.trim();
            let bText = bCell.textContent.trim();

            const aNum = parseFloat(aText.replace(/[^0-9.-]/g, ''));
            const bNum = parseFloat(bText.replace(/[^0-9.-]/g, ''));

            let comparison;
            if (!isNaN(aNum) && !isNaN(bNum)) {
                comparison = aNum - bNum;
            } else {
                comparison = aText.localeCompare(bText);
            }

            return direction === 'asc' ? comparison : -comparison;
        });

        rows.forEach(row => tbody.appendChild(row));
    }
});