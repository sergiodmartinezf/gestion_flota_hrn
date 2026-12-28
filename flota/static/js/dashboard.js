(function () {
    document.addEventListener('DOMContentLoaded', function () {
    const dataElement = document.getElementById('datos-costos-mensuales');
    const canvas = document.getElementById('grafico-costos-mensuales');
    if (!dataElement || !canvas || typeof Chart === 'undefined') return;

    const data = JSON.parse(dataElement.textContent);
    const currency = new Intl.NumberFormat('es-CL', {
        style: 'currency',
        currency: 'CLP',
        maximumFractionDigits: 0
    });

    new Chart(canvas, {
        type: 'line',
        data: {
            labels: data.etiquetas,
            datasets: [
                { label: 'Combustible', data: data.combustible, borderColor: '#0d6efd', backgroundColor: '#0d6efd', tension: 0.25 },
                { label: 'Arriendo', data: data.arriendo, borderColor: '#fd7e14', backgroundColor: '#fd7e14', tension: 0.25 },
                { label: 'Mantenimiento', data: data.mantenimiento, borderColor: '#198754', backgroundColor: '#198754', tension: 0.25 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            scales: {
                y: { beginAtZero: true, ticks: { callback: value => currency.format(value) } }
            },
            plugins: { tooltip: { callbacks: { label: context => `${context.dataset.label}: ${currency.format(context.parsed.y)}` } } }
        }
    });
    });
})();
