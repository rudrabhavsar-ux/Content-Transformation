async function request(path, { apiBase, apiKey, method = "GET", body, isForm = false } = {}) {
  const headers = {};
  if (!isForm && body !== undefined) headers["Content-Type"] = "application/json";
  if (apiKey) headers["x-api-key"] = apiKey;

  let res;
  try {
    res = await fetch(`${apiBase}${path}`, {
      method,
      headers,
      body: isForm ? body : body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error(`Could not reach ${apiBase} — is the backend running and CORS-allowed for this origin?`);
  }

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = data.detail || JSON.stringify(data);
    } catch {
      // response wasn't JSON — fall back to statusText
    }
    const err = new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    err.status = res.status;
    throw err;
  }
  return res;
}

export async function transformText(payload, ctx) {
  const res = await request("/transform", { ...ctx, method: "POST", body: payload });
  return res.json();
}

export async function transformPdf(formData, ctx) {
  const res = await request("/transform/pdf", { ...ctx, method: "POST", body: formData, isForm: true });
  return res.json();
}

export async function exportPdf(payload, ctx) {
  const res = await request("/export/pdf", { ...ctx, method: "POST", body: payload });
  return res.blob();
}

export async function getAudit(id, ctx) {
  const res = await request(`/audit/${encodeURIComponent(id)}`, ctx);
  return res.json();
}

export async function verifyChain(ctx) {
  const res = await request("/audit/verify/chain", ctx);
  return res.json();
}

export async function health(ctx) {
  const res = await request("/health", ctx);
  return res.json();
}
