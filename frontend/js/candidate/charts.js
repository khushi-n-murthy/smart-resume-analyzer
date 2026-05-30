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
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: 'y',
      plugins: {
        legend: { position: 'top' }
      },
      scales: {
        x: {
          stacked: true,
          min: 0,
          max: 1,
          ticks: {
            stepSize: 1,
            callback: (value) => (value === 1 ? '100%' : '0%')
          }
        },
        y: { stacked: true }
      },
      datasets: {
        bar: { barThickness: 18, borderRadius: 6 }
      }
    }
  });
}
