/**
 * PDF Editor — Client-side logic
 * Handles inline cell editing, change tracking, Find & Replace, and data submission.
 */

// ======== State ========
let changeCount = 0;
const changes = new Map(); // key: "rowIdx-colKey" → { original, current }

// ======== Inline Editing ========
document.addEventListener('click', (e) => {
    const cell = e.target.closest('.editable');
    if (cell && !cell.classList.contains('editing')) {
        startEditing(cell);
    }
});

function startEditing(cell) {
    // Close any other editing cells first
    document.querySelectorAll('.editing').forEach(c => finishEditing(c, false));

    const originalValue = cell.textContent.trim();
    const dataType = cell.dataset.type;

    cell.classList.add('editing');
    cell.dataset.originalValue = originalValue;

    const input = document.createElement('input');
    input.type = 'text';
    input.value = originalValue;

    if (dataType === 'number') {
        input.inputMode = 'decimal';
    }

    cell.textContent = '';
    cell.appendChild(input);
    input.focus();
    input.select();

    // Handle Enter / Escape / Tab
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            finishEditing(cell, true);
            // Move to next row same column
            const row = cell.parentElement;
            const cellIndex = Array.from(row.children).indexOf(cell);
            const nextRow = row.nextElementSibling;
            if (nextRow) {
                const nextCell = nextRow.children[cellIndex];
                if (nextCell && nextCell.classList.contains('editable')) {
                    startEditing(nextCell);
                }
            }
        } else if (e.key === 'Escape') {
            finishEditing(cell, false);
        } else if (e.key === 'Tab') {
            e.preventDefault();
            finishEditing(cell, true);
            // Move to next editable cell
            const allEditables = Array.from(document.querySelectorAll('.editable'));
            const currentIdx = allEditables.indexOf(cell);
            const nextIdx = e.shiftKey ? currentIdx - 1 : currentIdx + 1;
            if (nextIdx >= 0 && nextIdx < allEditables.length) {
                startEditing(allEditables[nextIdx]);
            }
        }
    });

    // Handle click outside
    input.addEventListener('blur', () => {
        // Small delay to allow click events to process first
        setTimeout(() => {
            if (cell.classList.contains('editing')) {
                finishEditing(cell, true);
            }
        }, 100);
    });
}

function finishEditing(cell, save) {
    const input = cell.querySelector('input');
    if (!input) return;

    const originalValue = cell.dataset.originalValue;
    const newValue = save ? input.value.trim() : originalValue;

    cell.classList.remove('editing');
    cell.textContent = newValue;

    // Track change
    const rowIdx = cell.parentElement.dataset.index;
    const key = cell.dataset.key;
    const changeKey = `${rowIdx}-${key}`;

    if (newValue !== originalValue) {
        if (!changes.has(changeKey)) {
            changes.set(changeKey, { original: originalValue, current: newValue });
            changeCount++;
        } else {
            changes.get(changeKey).current = newValue;
            // If reverted to original, remove from changes
            if (newValue === changes.get(changeKey).original) {
                changes.delete(changeKey);
                changeCount--;
            }
        }
        cell.classList.add('changed');
    } else {
        // Check if this was a previously changed cell being reverted
        if (changes.has(changeKey) && newValue === changes.get(changeKey).original) {
            changes.delete(changeKey);
            changeCount--;
            cell.classList.remove('changed');
        }
    }

    updateChangeCounter();
}

function updateChangeCounter() {
    const counter = document.getElementById('changeCounter');
    counter.textContent = `${changeCount} change${changeCount !== 1 ? 's' : ''}`;
    counter.style.color = changeCount > 0 ? '#3dd68c' : '';
}

// ======== Find & Replace ========
const findReplaceBtn = document.getElementById('findReplaceBtn');
const findReplaceModal = document.getElementById('findReplaceModal');
const closeFindReplace = document.getElementById('closeFindReplace');
const findInput = document.getElementById('findInput');
const replaceInput = document.getElementById('replaceInput');
const findBtn = document.getElementById('findBtn');
const replaceAllBtn = document.getElementById('replaceAllBtn');
const findResults = document.getElementById('findResults');
const caseSensitive = document.getElementById('caseSensitive');
const nameColumnsOnly = document.getElementById('nameColumnsOnly');

findReplaceBtn.addEventListener('click', () => {
    findReplaceModal.style.display = 'flex';
    findInput.focus();
});

closeFindReplace.addEventListener('click', () => {
    findReplaceModal.style.display = 'none';
    clearHighlights();
});

findReplaceModal.addEventListener('click', (e) => {
    if (e.target === findReplaceModal) {
        findReplaceModal.style.display = 'none';
        clearHighlights();
    }
});

// Keyboard shortcut: Ctrl+H
document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'h') {
        e.preventDefault();
        findReplaceModal.style.display = 'flex';
        findInput.focus();
    }
});

findBtn.addEventListener('click', () => {
    const query = findInput.value;
    if (!query) return;

    clearHighlights();
    const matches = findMatches(query);
    findResults.textContent = `Found ${matches.length} match${matches.length !== 1 ? 'es' : ''}`;

    matches.forEach(cell => cell.classList.add('found'));
});

replaceAllBtn.addEventListener('click', () => {
    const query = findInput.value;
    const replacement = replaceInput.value;
    if (!query) return;

    clearHighlights();
    const matches = findMatches(query);

    let replaced = 0;
    matches.forEach(cell => {
        const isCaseSens = caseSensitive.checked;
        const regex = new RegExp(escapeRegExp(query), isCaseSens ? 'g' : 'gi');
        const originalValue = cell.textContent.trim();
        const newValue = originalValue.replace(regex, replacement);

        if (newValue !== originalValue) {
            // Track change
            const rowIdx = cell.parentElement.dataset.index;
            const key = cell.dataset.key;
            const changeKey = `${rowIdx}-${key}`;

            if (!changes.has(changeKey)) {
                changes.set(changeKey, { original: originalValue, current: newValue });
                changeCount++;
            } else {
                changes.get(changeKey).current = newValue;
            }

            cell.textContent = newValue;
            cell.classList.add('changed');
            replaced++;
        }
    });

    findResults.textContent = `Replaced ${replaced} occurrence${replaced !== 1 ? 's' : ''}`;
    updateChangeCounter();
});

function findMatches(query) {
    const isCaseSens = caseSensitive.checked;
    const nameOnly = nameColumnsOnly.checked;
    const cells = document.querySelectorAll('.editable');
    const matches = [];

    cells.forEach(cell => {
        // Filter to name columns only if option checked
        if (nameOnly) {
            const key = cell.dataset.key;
            const isNameCol = ['employee_name', 'name_ecr', 'name_uan_repo'].includes(key);
            if (!isNameCol) return;
        }

        const text = cell.textContent.trim();
        const compareText = isCaseSens ? text : text.toLowerCase();
        const compareQuery = isCaseSens ? query : query.toLowerCase();

        if (compareText.includes(compareQuery)) {
            matches.push(cell);
        }
    });

    return matches;
}

function clearHighlights() {
    document.querySelectorAll('.found').forEach(c => c.classList.remove('found'));
}

function escapeRegExp(string) {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// ======== Download ========
document.getElementById('downloadBtn').addEventListener('click', () => {
    // Build the edited data object
    const editedData = JSON.parse(JSON.stringify(ORIGINAL_DATA));

    if (PDF_TYPE === 'esi') {
        // Update employee rows with any changes
        const rows = document.querySelectorAll('#tableBody tr');
        rows.forEach((row, idx) => {
            const editableCells = row.querySelectorAll('.editable');
            editableCells.forEach(cell => {
                const key = cell.dataset.key;
                const value = cell.textContent.trim();
                const dataType = cell.dataset.type;

                if (dataType === 'number') {
                    editedData.employees[idx][key] = parseFloat(value) || 0;
                } else {
                    editedData.employees[idx][key] = value;
                }
            });
        });
    } else {
        // Update member rows
        const rows = document.querySelectorAll('#tableBody tr');
        rows.forEach((row, idx) => {
            const editableCells = row.querySelectorAll('.editable');
            editableCells.forEach(cell => {
                const key = cell.dataset.key;
                const value = cell.textContent.trim();
                const dataType = cell.dataset.type;

                if (dataType === 'number') {
                    editedData.members[idx][key] = parseFloat(value) || 0;
                } else {
                    editedData.members[idx][key] = value;
                }
            });
        });
    }

    // Submit form
    document.getElementById('editedDataInput').value = JSON.stringify(editedData);
    document.getElementById('downloadForm').submit();
});
