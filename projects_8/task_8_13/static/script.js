const resultArea = document.getElementById("result-area");
const allButtons = document.querySelectorAll(".action-btn");

allButtons.forEach(btn => {
    btn.addEventListener("click", () => {
        if (btn.id === "clear-btn") {
            clearResult();
            return;
        }

        const action = btn.dataset.action;

        if (action === "metric") {
            loadMetric(btn.dataset.name);
        } else if (action === "chart") {
            loadChart(btn.dataset.kind);
        }
    });
});

// Загрузка числовой статистики без перезагрузки страницы
async function loadMetric(name) {
    showLoading("Загрузка...");

    try {
        const response = await fetch(`/api/metric/${name}`);
        if (!response.ok) {
            throw new Error(`Сервер вернул код ${response.status}`);
        }

        const data = await response.json();

        resultArea.innerHTML = `
            <div class="stat-card">
                <div class="label">${data.label}</div>
                <div class="value">${data.value}</div>
            </div>
        `;
    } catch (err) {
        showError("Не удалось загрузить статистику: " + err.message);
    }
}

// Загрузка графика без перезагрузки страницы
async function loadChart(kind) {
    showLoading("Загрузка...");

    try {
        const response = await fetch(`/api/chart/${kind}`);
        if (!response.ok) {
            throw new Error(`Сервер вернул код ${response.status}`);
        }

        const blob = await response.blob();
        const imgUrl = URL.createObjectURL(blob);

        resultArea.innerHTML = `
            <div class="chart-container">
                <img src="${imgUrl}" alt="График ${kind}">
            </div>
        `;
    } catch (err) {
        showError("Не удалось построить график: " + err.message);
    }
}

function showLoading(text) {
    resultArea.innerHTML = `<p class="loading">⏳ ${text}</p>`;
}

function showError(message) {
    resultArea.innerHTML = `<div class="error">❌ ${message}</div>`;
}

function clearResult() {
    resultArea.innerHTML =
        '<p class="placeholder">← Нажмите любую кнопку слева, чтобы рассчитать метрику или построить график</p>';
}
