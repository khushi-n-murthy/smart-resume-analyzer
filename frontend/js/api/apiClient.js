const API_BASE = 'http://localhost:5000';
export const ENDPOINTS = {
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

async function parseJsonResponse(res) {
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`Unexpected server response: ${text || res.statusText}`);
  }
}

export async function apiPost(url, formData) {
  const res = await fetch(url, {
    method: 'POST',
    mode: 'cors',
    body: formData,
  });
  if (!res.ok) {
    const payload = await parseJsonResponse(res).catch(() => null);
    throw new Error(payload?.error || `Server returned ${res.status}`);
  }
  const payload = await parseJsonResponse(res);
  return unwrapResponseEnvelope(payload);
}

export async function apiPostJSON(url, payload) {
  const res = await fetch(url, {
    method: 'POST',
    mode: 'cors',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const responseBody = await parseJsonResponse(res).catch(() => null);
    throw new Error(responseBody?.error || `Server returned ${res.status}`);
  }
  const responseBody = await parseJsonResponse(res);
  return unwrapResponseEnvelope(responseBody);
}
