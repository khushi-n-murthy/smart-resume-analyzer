const API_BASE = 'http://localhost:5000';
const ENDPOINTS = {
  analyze: `${API_BASE}/api/analyze`,
  rank: `${API_BASE}/api/recruiter/rank`,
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

let skillChart = null;
function renderSkillGapChart(chartData) {
  const canvas = document.getElementById('skillGapChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (skillChart) skillChart.destroy();
  skillChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [
        { label: 'Matched', data: chartData.matched, backgroundColor: '#22c55e' },
        { label: 'Missing', data: chartData.missing, backgroundColor: '#ef4444' },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: 'y',
      plugins: {
        legend: { position: 'top' },
      },
      scales: {
        x: {
          stacked: true,
          min: 0,
          max: 1,
          ticks: {
            stepSize: 1,
            callback: (value) => (value === 1 ? '100%' : '0%'),
          },
        },
        y: {
          stacked: true,
        },
      },
      datasets: {
        bar: {
          barThickness: 18,
          borderRadius: 6,
        },
      },
    },
  });
}

const MOCK = {
  success: true,
  ats_score: 78,
  matched_keywords: ['python', 'flask', 'sql'],
  missing_keywords: ['docker', 'kubernetes'],
  cover_letter: 'Dear Hiring Manager, I am excited to apply...',
  career_roadmap: ['Learn Docker basics', 'Complete AWS cert'],
  optimizer_suggestions: ['Add metrics to achievements', 'Use stronger action verbs'],
  skill_gap_chart_data: {
    labels: ['python', 'flask', 'sql', 'docker', 'kubernetes'],
    matched: [1, 1, 1, 0, 0],
    missing: [0, 0, 0, 1, 1],
  },
};

const USE_MOCK = false;

let dropZone, resumeInput, fileFeedback, selectedFileName, browseBtn;
let jobDescriptionInput, analyzeBtn, loader, resultsSection;
let atsScoreText, scoreRing, matchedContainer, missingContainer;
let coverLetterTextarea, copyCoverLetterBtn;
let careerRoadmapList, optimizerSuggestionsList;

function init() {
  console.log('[ResumeAI] candidate upload script loaded');
  dropZone = document.getElementById('dropZone');
  resumeInput = document.getElementById('resumeFile');
  fileFeedback = document.getElementById('fileFeedback');
  selectedFileName = document.getElementById('selectedFileName');
  browseBtn = document.getElementById('browseBtn');
  jobDescriptionInput = document.getElementById('jobDescription');
  analyzeBtn = document.getElementById('analyzeBtn');
  loader = document.getElementById('loader');
  resultsSection = document.getElementById('results');
  atsScoreText = document.getElementById('atsScore');
  scoreRing = document.getElementById('scoreRing');
  matchedContainer = document.getElementById('matchedKeywords');
  missingContainer = document.getElementById('missingKeywords');
  coverLetterTextarea = document.getElementById('coverLetterTextarea');
  copyCoverLetterBtn = document.getElementById('copyCoverLetterBtn');
  careerRoadmapList = document.getElementById('careerRoadmap');
  optimizerSuggestionsList = document.getElementById('optimizerSuggestions');

  if (browseBtn && resumeInput) {
    browseBtn.addEventListener('click', () => resumeInput.click());
    console.log('[ResumeAI] browse button attached');
  }

  if (resumeInput) {
    resumeInput.addEventListener('change', handleFileSelect);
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
      if (e.target !== browseBtn && resumeInput) {
        resumeInput.click();
      }
    });
  }

  if (analyzeBtn) {
    analyzeBtn.addEventListener('click', analyzeResume);
    console.log('[ResumeAI] analyze button attached');
  }

  if (copyCoverLetterBtn) {
    copyCoverLetterBtn.addEventListener('click', copyCoverLetterToClipboard);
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
  if (files.length && resumeInput) {
    resumeInput.files = files;
    updateFileFeedback(files[0]);
  }
}

function handleFileSelect(e) {
  if (e.target.files.length) {
    updateFileFeedback(e.target.files[0]);
  }
}

function updateFileFeedback(file) {
  if (selectedFileName && fileFeedback) {
    selectedFileName.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    fileFeedback.classList.remove('hidden');
    fileFeedback.classList.add('flex');
  }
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
  if (analyzeBtn) {
    analyzeBtn.disabled = show;
  }
  if (show && loader) {
    loader.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
}

function copyCoverLetterToClipboard() {
  if (!coverLetterTextarea) return;
  const content = coverLetterTextarea.value;
  if (!content) {
    alert('No cover letter content to copy!');
    return;
  }

  navigator.clipboard.writeText(content).then(() => {
    const originalText = copyCoverLetterBtn.innerHTML;
    copyCoverLetterBtn.innerHTML = `
      <svg class="h-4 w-4 text-emerald-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
      </svg>
      <span class="text-emerald-600 dark:text-emerald-400">Copied!</span>
    `;
    setTimeout(() => {
      copyCoverLetterBtn.innerHTML = originalText;
    }, 1500);
  }).catch(() => {
    alert('Failed to copy text. Please select and copy manually.');
  });
}

function analyzeResume() {
  const file = resumeInput?.files?.[0];
  const jdText = jobDescriptionInput?.value.trim();

  if (!file) {
    alert('Please upload a resume file (PDF or DOCX).');
    return;
  }
  if (!jdText) {
    alert('Please enter a job description to match against.');
    return;
  }

  showLoading(true);

  const formData = new FormData();
  formData.append('resume', file);
  formData.append('job_description', jdText);

  apiPost(ENDPOINTS.analyze, formData).then((data) => {
    renderResults(data);
  }).catch((error) => {
    alert(error.message || 'An error occurred during resume analysis.');
  }).finally(() => {
    showLoading(false);
  });
}

function renderResults(data) {
  if (!resultsSection) return;

  resultsSection.classList.remove('hidden');

  if (atsScoreText) {
    atsScoreText.textContent = data.ats_score;
  }
  if (scoreRing) {
    scoreRing.style.setProperty('--pct', `calc(${data.ats_score} * 3.6deg)`);
  }

  if (matchedContainer) {
    matchedContainer.innerHTML = '';
    if (data.matched_keywords && data.matched_keywords.length) {
      data.matched_keywords.forEach((keyword) => {
        const badge = document.createElement('span');
        badge.className = 'px-3 py-1 bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-400 text-xs font-bold rounded-full border border-emerald-200 dark:border-emerald-900/50 shadow-sm transition-all hover:scale-105 duration-200';
        badge.textContent = keyword;
        matchedContainer.appendChild(badge);
      });
    } else {
      matchedContainer.innerHTML = '<p class="text-sm text-slate-500 dark:text-slate-400 italic">None identified</p>';
    }
  }

  if (missingContainer) {
    missingContainer.innerHTML = '';
    if (data.missing_keywords && data.missing_keywords.length) {
      data.missing_keywords.forEach((keyword) => {
        const badge = document.createElement('span');
        badge.className = 'px-3 py-1 bg-rose-100 dark:bg-rose-950/60 text-rose-800 dark:text-rose-400 text-xs font-bold rounded-full border border-rose-200 dark:border-rose-900/50 shadow-sm transition-all hover:scale-105 duration-200';
        badge.textContent = keyword;
        missingContainer.appendChild(badge);
      });
    } else {
      missingContainer.innerHTML = '<p class="text-sm text-slate-500 dark:text-slate-400 italic">None identified</p>';
    }
  }

  if (coverLetterTextarea) {
    coverLetterTextarea.value = data.cover_letter || '';
  }

  if (careerRoadmapList) {
    careerRoadmapList.innerHTML = '';
    if (data.career_roadmap && data.career_roadmap.length) {
      data.career_roadmap.forEach((item, index) => {
        const li = document.createElement('li');
        li.className = 'flex items-start space-x-3 text-sm';
        li.innerHTML = `
          <span class="flex-shrink-0 flex items-center justify-center w-5 h-5 bg-sky-100 dark:bg-sky-950 text-sky-600 dark:text-sky-400 text-xs font-bold rounded-full mt-0.5">
            ${index + 1}
          </span>
          <span class="text-slate-700 dark:text-slate-300 leading-relaxed">${item}</span>
        `;
        careerRoadmapList.appendChild(li);
      });
    } else {
      careerRoadmapList.innerHTML = '<li class="text-slate-500 dark:text-slate-400 italic text-sm">No roadmap data provided.</li>';
    }
  }

  if (optimizerSuggestionsList) {
    optimizerSuggestionsList.innerHTML = '';
    if (data.optimizer_suggestions && data.optimizer_suggestions.length) {
      data.optimizer_suggestions.forEach((item, index) => {
        const li = document.createElement('li');
        li.className = 'flex items-start space-x-3 text-sm';
        li.innerHTML = `
          <span class="flex-shrink-0 flex items-center justify-center w-5 h-5 bg-indigo-100 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 text-xs font-bold rounded-full mt-0.5">
            ${index + 1}
          </span>
          <span class="text-slate-700 dark:text-slate-300 leading-relaxed">${item}</span>
        `;
        optimizerSuggestionsList.appendChild(li);
      });
    } else {
      optimizerSuggestionsList.innerHTML = '<li class="text-slate-500 dark:text-slate-400 italic text-sm">No suggestions provided.</li>';
    }
  }

  if (data.skill_gap_chart_data) {
    renderSkillGapChart(data.skill_gap_chart_data);
  }
}

document.addEventListener('DOMContentLoaded', init);
