const API_BASE = 'http://localhost:5000';
const ENDPOINTS = {
  analyze: `${API_BASE}/api/analyze`,
  rank: `${API_BASE}/api/recruiter/bulk-analyze`,
  coverLetter: `${API_BASE}/api/generate/cover-letter`,
};

function unwrapResponseEnvelope(response) {
  if (!response || typeof response !== 'object') {
    throw new Error('Invalid server response');
  }

  if (!response.success) {
    throw new Error(response.error || 'Server error');
  }

  if (!response.data) {
    throw new Error('Server returned no payload');
  }

  return response.data;
}

function parseJsonResponse(res) {
  return res.text().then((text) => {
    try {
      return JSON.parse(text);
    } catch {
      throw new Error(`Unexpected server response: ${text || res.statusText}`);
    }
  });
}

function apiPost(url, formData) {
  return fetch(url, {
    method: 'POST',
    mode: 'cors',
    body: formData,
  }).then((res) => {
    if (!res.ok) {
      return parseJsonResponse(res)
        .catch(() => null)
        .then((payload) => {
          throw new Error(payload?.error || `Server returned ${res.status}`);
        });
    }
    return parseJsonResponse(res).then(unwrapResponseEnvelope);
  });
}

const MOCK_RANK = {
  success: true,
  ranked_candidates: [
    { rank: 1, name: 'Alice', score: 91, email: 'alice@mail.com', file: 'alice_cv.pdf' },
    { rank: 2, name: 'Bob', score: 74, email: 'bob@mail.com', file: 'bob_cv.pdf' }
  ],
  total_processed: 2,
  chart_data: { labels: ['Alice', 'Bob'], scores: [91, 74] }
};

const USE_MOCK = false;

let dropZone, resumeFilesInput, filesFeedback, filesCountText, filesList, browseBtn;
let jobDescriptionInput, rankBtn, loader, resultsSection, rankingTableBody;
let candidateChart = null;

function init() {
  console.log('[ResumeAI] recruiter upload script loaded');
  dropZone = document.getElementById('dropZone');
  resumeFilesInput = document.getElementById('resumeFiles');
  filesFeedback = document.getElementById('filesFeedback');
  filesCountText = document.getElementById('filesCountText');
  filesList = document.getElementById('filesList');
  browseBtn = document.getElementById('browseBtn');
  jobDescriptionInput = document.getElementById('jobDescription');
  rankBtn = document.getElementById('rankBtn');
  loader = document.getElementById('loader');
  resultsSection = document.getElementById('results');
  rankingTableBody = document.getElementById('rankingTableBody');

  if (browseBtn && resumeFilesInput) {
    browseBtn.addEventListener('click', () => resumeFilesInput.click());
    console.log('[ResumeAI] browse button attached');
  }

  if (resumeFilesInput) {
    resumeFilesInput.addEventListener('change', handleFilesSelect);
  }

  if (dropZone) {
    ['dragenter', 'dragover'].forEach((eventName) => {
      dropZone.addEventListener(eventName, highlight, false);
    });
    ['dragleave', 'drop'].forEach((eventName) => {
      dropZone.addEventListener(eventName, unhighlight, false);
    });
    dropZone.addEventListener('drop', handleDrop, false);
    dropZone.addEventListener('click', (e) => {
      if (e.target !== browseBtn && resumeFilesInput) {
        resumeFilesInput.click();
      }
    });
  }

  if (rankBtn) {
    rankBtn.addEventListener('click', rankCandidates);
    console.log('[ResumeAI] rank button attached');
  }
}

function highlight(e) {
  e.preventDefault();
  e.stopPropagation();
  dropZone.classList.add('border-sky-500', 'bg-sky-50/20', 'dark:bg-sky-900/10');
}

function unhighlight(e) {
  e.preventDefault();
  e.stopPropagation();
  dropZone.classList.remove('border-sky-500', 'bg-sky-50/20', 'dark:bg-sky-900/10');
}

function handleDrop(e) {
  e.preventDefault();
  e.stopPropagation();
  const dt = e.dataTransfer;
  const files = dt.files;
  if (files.length) {
    resumeFilesInput.files = files;
    updateFilesFeedback(files);
  }
}

function handleFilesSelect(e) {
  if (e.target.files.length) {
    updateFilesFeedback(e.target.files);
  }
}

function updateFilesFeedback(files) {
  if (!filesFeedback || !filesCountText || !filesList) return;

  filesCountText.textContent = `${files.length} file(s) selected`;
  filesList.innerHTML = '';

  for (let i = 0; i < Math.min(files.length, 50); i++) {
    const li = document.createElement('li');
    li.textContent = `${files[i].name} (${(files[i].size / 1024).toFixed(1)} KB)`;
    filesList.appendChild(li);
  }

  if (files.length > 50) {
    const li = document.createElement('li');
    li.className = 'text-rose-500 font-bold';
    li.textContent = `... and ${files.length - 50} more (maximum 50 files allowed)`;
    filesList.appendChild(li);
  }

  filesFeedback.classList.remove('hidden');
  filesFeedback.classList.add('flex');
}

function rankCandidates() {
  const files = resumeFilesInput?.files;
  const jdText = jobDescriptionInput?.value.trim();

  if (!files || files.length === 0) {
    alert('Please upload at least one candidate resume.');
    return;
  }
  if (!jdText) {
    alert('Please enter the job description for ranking.');
    return;
  }

  showLoading(true);

  let promise;
  if (USE_MOCK) {
    promise = new Promise((resolve) => setTimeout(() => resolve(MOCK_RANK), 1000));
  } else {
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append('resumes[]', files[i]);
    }
    formData.append('job_description', jdText);
    promise = apiPost(ENDPOINTS.rank, formData);
  }

  promise.then((data) => {
    const ranked = data.ranked_candidates || data.ranked || [];
    const chartData = data.chart_data || buildChartData(ranked);
    renderRankingTable(ranked);
    renderCandidateChart(chartData);
  }).catch((error) => {
    alert(error.message || 'An error occurred while ranking candidates.');
  }).finally(() => {
    showLoading(false);
  });
}

function renderRankingTable(candidates) {
  if (!rankingTableBody || !resultsSection) return;

  rankingTableBody.innerHTML = '';

  if (candidates && candidates.length) {
    candidates.forEach((candidate) => {
      const displayName = candidate.name || candidate.candidate_name || candidate.filename || 'Unknown';
      const displayScore = candidate.score ?? candidate.ats_score ?? 0;

      const tr = document.createElement('tr');
      tr.className = 'hover:bg-slate-100/50 dark:hover:bg-slate-800/40 transition-colors';
      tr.innerHTML = `
        <td class="py-4 px-4 font-extrabold text-slate-900 dark:text-white">
          <span class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-slate-100 dark:bg-slate-700 text-xs">
            #${candidate.rank}
          </span>
        </td>
        <td class="py-4 px-4 font-bold text-slate-800 dark:text-slate-200">
          ${displayName}
        </td>
        <td class="py-4 px-4 text-slate-500 dark:text-slate-400">
          ${candidate.email || 'N/A'}
        </td>
        <td class="py-4 px-4 text-right font-extrabold text-sky-600 dark:text-sky-400">
          ${displayScore}%
        </td>
      `;
      rankingTableBody.appendChild(tr);
    });
  } else {
    rankingTableBody.innerHTML = `
      <tr>
        <td colspan="4" class="py-8 text-center text-slate-500 italic">No candidates parsed successfully.</td>
      </tr>
    `;
  }

  resultsSection.classList.remove('hidden');
}

function buildChartData(ranked) {
  if (!Array.isArray(ranked)) {
    return { labels: [], scores: [] };
  }
  return {
    labels: ranked.map((candidate) => candidate.name || candidate.candidate_name || candidate.filename || 'Candidate'),
    scores: ranked.map((candidate) => candidate.score ?? candidate.ats_score ?? 0),
  };
}

function renderCandidateChart(chartData) {
  if (!chartData || !Array.isArray(chartData.labels) || !Array.isArray(chartData.scores)) {
    return;
  }

  const canvas = document.getElementById('candidateScoreChart');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  if (candidateChart) {
    candidateChart.destroy();
  }

  candidateChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [
        {
          label: 'Match Score (%)',
          data: chartData.scores,
          backgroundColor: '#2e86ab',
          borderWidth: 0,
          borderRadius: 6,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          max: 100,
          ticks: { stepSize: 20 }
        }
      },
      plugins: { legend: { display: false } }
    }
  });
}

function showLoading(show) {
  if (loader) {
    if (show) {
      loader.classList.remove('hidden');
      loader.classList.add('flex');
    } else {
      loader.classList.add('hidden');
      loader.classList.remove('flex');
    }
  }
  if (rankBtn) {
    rankBtn.disabled = show;
  }
  if (show && resultsSection) {
    resultsSection.classList.add('hidden');
  }
  if (show && loader) {
    loader.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
}

document.addEventListener('DOMContentLoaded', init);
