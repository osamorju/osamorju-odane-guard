/**
 * Odane Guard - API client shared by the Outlook add-in and the dashboard.
 * Talks to the back-end described in thesis Table 5.1.
 *
 * Configure before this script loads, if needed:
 *   window.ODANE_API_URL   = 'https://api.example.org/api/v1';
 *   window.ODANE_API_TOKEN = '<JWT>';   // only when the back-end has JWT auth enabled
 */
const OdaneAPI = (() => {
  const BASE_URL = (typeof window !== 'undefined' && window.ODANE_API_URL) || 'http://localhost:8000/api/v1';

  async function request(method, path, body = null, asText = false) {
    const headers = { 'Content-Type': 'application/json' };
    const token = typeof window !== 'undefined' && (window.ODANE_API_TOKEN || localStorage.getItem('odane_token'));
    if (token) headers.Authorization = 'Bearer ' + token;
    const res = await fetch(`${BASE_URL}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      const msg = typeof err.detail === 'string' ? err.detail : (err.title || res.statusText);
      throw new Error(`${msg} (HTTP ${res.status})`);
    }
    return asText ? res.text() : res.json();
  }

  return {
    baseUrl: BASE_URL,
    /** Synchronous classification. `headers` = raw header block (enables SPF/DKIM/DMARC features). */
    scanParts({ subject = '', body = '', sender = '', headers = '' }, source = 'api', includeShap = true) {
      return request('POST', '/scan', { subject, body, sender, headers: headers || null, include_shap: includeShap, source });
    },
    scanRaw(rawEmail, source = 'api') { return request('POST', '/scan', { raw_email: rawEmail, source }); },
    /** Table 5.1 asynchronous pair */
    classify(payload) { return request('POST', '/classify', payload); },
    result(taskId) { return request('GET', `/result/${taskId}`); },
    bulk(emails) { return request('POST', '/bulk', { emails }); },
    domain(urlOrDomain) { return request('GET', `/url?u=${encodeURIComponent(urlOrDomain)}`); },
    health() { return request('GET', '/health'); },
    status() { return request('GET', '/health'); },
    metrics() { return request('GET', '/metrics'); },
    detections(params = {}) { return request('GET', '/detections?' + new URLSearchParams(params)); },
    evaluation() { return request('GET', '/models/evaluation'); },
    feedback(predictionId, trueLabel, note = '') {
      return request('POST', '/feedback', { prediction_id: predictionId, true_label: trueLabel, feedback_note: note });
    },
    features(predictionId) { return request('GET', `/features/${predictionId}`); },
    exportCsv() { return request('GET', '/export/csv', null, true); },
    exportCef() { return request('GET', '/export/cef', null, true); },
  };
})();
if (typeof module !== 'undefined') module.exports = OdaneAPI;
