const BASE_URL = "http://localhost:8000";

export async function submitExtraction(file, schemaHint) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(
    `${BASE_URL}/extract?schema_hint=${encodeURIComponent(schemaHint)}`,
    { method: "POST", body: formData }
  );

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `upload failed (${res.status})`);
  }
  return res.json(); // { job_id, status }
}

export async function getStatus(jobId) {
  const res = await fetch(`${BASE_URL}/extract/${jobId}/status`);
  if (!res.ok) throw new Error(`status check failed (${res.status})`);
  return res.json();
}

export async function getResult(jobId) {
  const res = await fetch(`${BASE_URL}/extract/${jobId}/result`);
  if (!res.ok) throw new Error(`result fetch failed (${res.status})`);
  return res.json();
}
