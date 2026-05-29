let skillChart = null;

export function renderSkillGapChart(chartData) {
  const ctx = document.getElementById('skillGapChart').getContext('2d');
  if (skillChart) skillChart.destroy();
  skillChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [
        { label: 'Matched', data: chartData.matched, backgroundColor: '#22c55e' },
        { label: 'Missing', data: chartData.missing, backgroundColor: '#ef4444' }
      ]
    },
    options: { responsive: true, plugins: { legend: { position: 'top' } } }
  });
}
