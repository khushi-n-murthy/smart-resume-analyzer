const API_BASE = 'http://localhost:5000';
export const ENDPOINTS = {
  analyze: `${API_BASE}/api/analyze`,
  rank: `${API_BASE}/api/recruiter/rank`,
  coverLetter: `${API_BASE}/api/generate/cover-letter`,
};

export async function apiPost(url, formData) {
  const res = await fetch(url, { method: 'POST', body: formData });
  const data = await res.json();
  if (!data.success) throw new Error(data.error || 'Server error');
  return data;
}

export async function apiPostJSON(url, payload) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (!data.success) throw new Error(data.error || 'Server error');
  return data;
}
