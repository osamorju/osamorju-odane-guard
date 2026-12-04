/**
 * Odane Guard - Security dashboard (thesis Section 5.4.1)
 * Every number on every page comes from the back-end API:
 *   /health, /metrics, /detections, /models/evaluation, /scan, /export/*
 * There is no demo or fallback data: when the API is unreachable the
 * dashboard says so instead of showing invented values.
 */

const PAGE_TITLES = {
  overview: ['Overview', 'Live activity since the API started'],
  detections: ['Detections', 'Audit log of classified emails'],
  models: ['Models', 'Held-out test results from the last training run'],
  scan: ['Manual Scan', 'Analyse an individual email'],
};
const SEV = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFORMATIONAL'];
const SEV_COL = ['#f85149', '#d85e1a', '#d29922', '#3fb950', '#1f6824'];
const LABELS = { decision_tree: 'Decision Tree', logistic_regression: 'Logistic Regression', random_forest: 'Random Forest', xgboost: 'XGBoost' };
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const charts = {};

document.querySelectorAll('.nav-item').forEach(l => l.addEventListener('click', e => { e.preventDefault(); navigateTo(l.dataset.page); }));
function navigateTo(page) {
  document.querySelectorAll('.nav-item').forEach(l => l.classList.toggle('active', l.dataset.page === page));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === 'page-' + page));
  const [t, sub] = PAGE_TITLES[page];
  document.getElementById('page-title').textContent = t; document.getElementById('page-sub').textContent = sub;
  if (page === 'models') loadModels();
  if (page === 'detections') applyFilters();
}

window.addEventListener('DOMContentLoaded', () => {
  refreshData();
  setInterval(refreshData, 10000);
});

async function refreshData() {
  await checkApiStatus();
  await loadMetrics();
  await loadRecent();
}

async function checkApiStatus() {
  const dot = document.getElementById('status-dot'), text = document.getElementById('status-text');
  try {
    const h = await OdaneAPI.health();
    const ok = h.models_loaded && h.models_loaded.length;
    dot.className = 'status-dot ' + (ok ? 'online' : 'offline');
    text.textContent = ok ? `API online · ${h.model_version}` : 'API up · models not trained';
    const s = h.uptime_seconds; document.getElementById('uptime-badge').textContent = `↑ ${Math.floor(s / 3600)}h ${Math.floor(s % 3600 / 60)}m`;
    return true;
  } catch {
    dot.className = 'status-dot offline'; text.textContent = 'API offline';
    document.getElementById('live-badge').textContent = '● API offline — no data';
    return false;
  }
}

function setKPI(id, v) { document.getElementById(id).textContent = v; }

async function loadMetrics() {
  let m;
  try { m = await OdaneAPI.metrics(); } catch { ['kpi-total', 'kpi-phishing', 'kpi-legit', 'kpi-latency'].forEach(i => setKPI(i, '—')); return; }
  setKPI('kpi-total', m.total.toLocaleString());
  setKPI('kpi-phishing', m.phishing.toLocaleString());
  setKPI('kpi-legit', m.legitimate.toLocaleString());
  setKPI('kpi-latency', m.avg_inference_ms.toFixed(1) + ' ms');
  setKPI('kpi-phish-rate', `${(100 * m.phishing_rate).toFixed(1)}% phishing rate`);
  setKPI('kpi-model-ms', `model ${m.avg_model_ms.toFixed(2)} ms · rest is features + SHAP`);
  setKPI('kpi-agree', `all 4 models agree on ${(100 * m.all_models_agree_rate).toFixed(0)}%`);
  setKPI('kpi-cache', `cache hit rate ${(100 * m.cache_hit_rate).toFixed(0)}%`);
  document.getElementById('live-badge').textContent = '● LIVE';
  drawVolume(m.hourly_volume); drawSeverity(m.severity_distribution);
}

function chart(id, cfg) { if (charts[id]) charts[id].destroy(); charts[id] = new Chart(document.getElementById(id), cfg); }
const grid = 'rgba(33,38,45,1)', tick = '#768390';

function drawVolume(h) {
  chart('chart-volume', { type: 'line', data: { labels: h.map(x => x.hour), datasets: [
    { label: 'Phishing', data: h.map(x => x.phishing), borderColor: '#f85149', backgroundColor: 'rgba(248,81,73,0.08)', tension: .35, pointRadius: 2, fill: true },
    { label: 'Legitimate', data: h.map(x => x.legitimate), borderColor: '#3fb950', backgroundColor: 'rgba(63,185,80,0.06)', tension: .35, pointRadius: 2, fill: true }] },
    options: { animation: false, plugins: { legend: { labels: { color: tick, boxWidth: 10 } } }, scales: { x: { ticks: { color: tick }, grid: { color: grid } }, y: { beginAtZero: true, ticks: { color: tick, precision: 0 }, grid: { color: grid } } }, responsive: true, maintainAspectRatio: true, aspectRatio: 2.6 } });
}
function drawSeverity(d) {
  chart('chart-severity', { type: 'doughnut', data: { labels: SEV.map(s => s[0] + s.slice(1).toLowerCase()), datasets: [{ data: SEV.map(s => d[s] || 0), backgroundColor: SEV_COL, borderWidth: 0 }] },
    options: { animation: false, cutout: '65%', plugins: { legend: { position: 'bottom', labels: { color: tick, boxWidth: 10, font: { size: 10 } } } }, responsive: true, maintainAspectRatio: true, aspectRatio: 1.1 } });
}

const t = iso => new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
const sevBadge = s => s === 'CRITICAL' ? 'badge-critical' : s === 'HIGH' ? 'badge-danger' : s === 'MEDIUM' ? 'badge-warning' : s === 'LOW' ? 'badge-info' : 'badge-safe';
const scoreCls = p => p >= 0.8 ? 'high' : p >= 0.52 ? 'med' : 'low';

async function loadRecent() {
  const tb = document.getElementById('detections-tbody');
  try {
    const rows = await OdaneAPI.detections({ n: 8, label: 'PHISHING' });
    tb.innerHTML = rows.length ? rows.map(d => `<tr><td>${t(d.timestamp)}</td>
      <td style="color:var(--text);font-size:11px;max-width:140px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(d.sender || '—')}</td>
      <td style="color:var(--text2);font-size:11px;max-width:140px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(d.subject || '—')}</td>
      <td class="score-cell ${scoreCls(d.phishing_prob)}">${d.phishing_prob.toFixed(3)}</td>
      <td><span class="badge badge-danger">${d.action}</span></td><td><span class="badge ${sevBadge(d.severity)}">${d.severity}</span></td></tr>`).join('')
      : '<tr><td colspan="6" style="color:var(--text3)">No phishing detections yet.</td></tr>';
  } catch { tb.innerHTML = '<tr><td colspan="6" style="color:var(--text3)">API offline — no data.</td></tr>'; }
}

async function applyFilters() {
  const tb = document.getElementById('all-detections-tbody');
  try {
    const rows = await OdaneAPI.detections({ n: 500, label: document.getElementById('filter-label').value,
      severity: document.getElementById('filter-severity').value, search: document.getElementById('filter-search').value });
    tb.innerHTML = rows.length ? rows.map(d => `<tr><td style="font-family:var(--mono);color:var(--text3)">${d.prediction_id.slice(0, 8)}</td><td>${t(d.timestamp)}</td>
      <td style="max-width:160px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--text)">${esc(d.sender || '—')}</td>
      <td class="score-cell ${scoreCls(d.phishing_prob)}">${d.phishing_prob.toFixed(3)}</td>
      <td><span class="badge ${d.label === 'PHISHING' ? 'badge-danger' : 'badge-safe'}">${d.label}</span></td>
      <td><span class="badge ${d.action === 'BLOCK' ? 'badge-danger' : d.action === 'QUARANTINE' ? 'badge-warning' : d.action === 'REVIEW' ? 'badge-info' : 'badge-safe'}">${d.action}</span></td>
      <td style="font-family:var(--mono);color:var(--text3)">${d.inference_time_ms.toFixed(1)} ms</td></tr>`).join('')
      : '<tr><td colspan="7" style="color:var(--text3)">No matching detections.</td></tr>';
  } catch { tb.innerHTML = '<tr><td colspan="7" style="color:var(--text3)">API offline — no data.</td></tr>'; }
}

async function exportSiem(kind) {
  try {
    const txt = kind === 'csv' ? await OdaneAPI.exportCsv() : await OdaneAPI.exportCef();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([txt], { type: 'text/plain' }));
    a.download = `odane_guard_detections.${kind === 'csv' ? 'csv' : 'cef'}`; a.click();
  } catch (e) { alert('Export failed: ' + e.message); }
}

async function loadModels() {
  const g = document.getElementById('model-grid'), note = document.getElementById('model-note');
  let r;
  try { r = await OdaneAPI.evaluation(); } catch (e) { g.innerHTML = `<div class="ms-bar-label">No evaluation report available (${esc(e.message)}). Run train.py on the dataset first.</div>`; return; }
  const pct = v => (100 * v).toFixed(1) + '%';
  g.innerHTML = ['xgboost', 'random_forest', 'logistic_regression', 'decision_tree'].map(k => {
    const m = r.models[k], o = m.test.overall, ph = m.test.phishing;
    return `<div class="model-stat-card ${k === 'xgboost' ? 'primary' : ''}">
      <div class="ms-name">${LABELS[k]} ${k === 'xgboost' ? '<span class="ms-badge">Decision model</span>' : '<span class="ms-badge" style="opacity:.7">Advisory</span>'}</div>
      <div class="ms-metrics">
        <div class="ms-metric"><span>Accuracy</span><strong>${pct(o.accuracy)}</strong></div>
        <div class="ms-metric"><span>F1 (phishing)</span><strong>${ph.f1.toFixed(3)}</strong></div>
        <div class="ms-metric"><span>Recall</span><strong>${pct(ph.recall)}</strong></div>
        <div class="ms-metric"><span>Precision</span><strong>${pct(ph.precision)}</strong></div>
        <div class="ms-metric"><span>AUC-ROC</span><strong>${m.auc_delong.auc.toFixed(3)}</strong></div>
        <div class="ms-metric"><span>Latency</span><strong>${m.timing.prediction_ms_per_email_single.toFixed(2)} ms</strong></div>
      </div>
      <div class="ms-bar-label">Test accuracy (95% CI ${pct(m.accuracy_ci.ci_lower)}–${pct(m.accuracy_ci.ci_upper)})</div>
      <div class="ms-bar-track"><div class="ms-bar-fill ${k === 'xgboost' ? '' : 'secondary'}" style="width:${pct(o.accuracy)}"></div></div></div>`;
  }).join('');
  const d = r.dataset, dep = r.deployed_xgboost;
  note.textContent = `Test set: ${d.composition.test.total} emails (${d.composition.test.phishing} phishing). Models compared at threshold 0.5. ` +
    `Deployed XGBoost (Platt-calibrated, threshold ${dep.threshold}): accuracy ${pct(dep.test.overall.accuracy)}, FNR ${pct(dep.error_rates.FNR)}, FPR ${pct(dep.error_rates.FPR)}.`;
  const top = (r.global_shap || []).slice(0, 15);
  chart('chart-shap', { type: 'bar', data: { labels: top.map(x => x.feature), datasets: [{ data: top.map(x => x.mean_abs_shap), backgroundColor: '#d97706', borderRadius: 4 }] },
    options: { indexAxis: 'y', animation: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: tick }, grid: { color: grid } }, y: { ticks: { color: '#8b949e', font: { size: 11, family: "'DM Mono', monospace" } }, grid: { display: false } } }, responsive: true, maintainAspectRatio: true, aspectRatio: 1.8 } });
}

async function runManualScan() {
  const sender = document.getElementById('scan-from').value.trim(), subject = document.getElementById('scan-subject').value.trim(), body = document.getElementById('scan-body').value.trim();
  if (!body && !subject) { alert('Please enter at least a subject or body.'); return; }
  const btn = document.querySelector('.scan-btn'); btn.textContent = 'Analysing…'; btn.disabled = true;
  document.getElementById('scan-placeholder').classList.add('hidden');
  const el = document.getElementById('scan-result-content');
  try {
    renderManualResult(await OdaneAPI.scanParts({ subject, body, sender }, 'dashboard', true));
  } catch (e) {
    el.innerHTML = `<div class="result-verdict-block phishing"><div class="rv-label phishing">No result</div><div class="rv-prob">${esc(e.message)} — the dashboard does not show simulated results.</div></div>`;
    el.classList.remove('hidden');
  } finally {
    btn.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg> Analyse Email`;
    btn.disabled = false; refreshData();
  }
}

function renderManualResult(r) {
  const isPhish = r.label === 'PHISHING', cls = isPhish ? 'phishing' : 'legitimate';
  const tf = (r.top_features || []).filter(f => Math.abs(f.shap_value) > 1e-6);
  const max = Math.max(...tf.map(f => Math.abs(f.shap_value)), 1e-6);
  const el = document.getElementById('scan-result-content');
  el.innerHTML = `<div class="result-verdict-block ${cls}"><div class="rv-label ${cls}">${r.label}</div>
    <div class="rv-prob">XGBoost ${r.phishing_prob.toFixed(4)} (threshold ${r.threshold}) · ${r.confidence} confidence · ${r.severity} · ${r.action} · ${r.inference_time_ms.toFixed(1)} ms<br/>
    Advisory: RF ${r.reference_scores.random_forest.toFixed(3)} · LR ${r.reference_scores.logistic_regression.toFixed(3)} · DT ${r.reference_scores.decision_tree.toFixed(3)} · ${r.models_agreeing}/4 agree</div></div>
    ${tf.length ? `<div class="rv-shap"><div class="rv-shap-title">SHAP feature contributions</div>${tf.map(f => { const pos = f.shap_value > 0, col = pos ? '#f85149' : '#3fb950';
      return `<div class="rv-feat-row"><span class="rv-feat-name">${esc(f.feature)}</span><div class="rv-feat-bar"><div class="rv-feat-fill" style="width:${(Math.abs(f.shap_value) / max * 100).toFixed(0)}%;background:${col}"></div></div><span class="rv-feat-val" style="color:${col}">${pos ? '+' : ''}${f.shap_value.toFixed(3)}</span></div>`; }).join('')}</div>` : ''}`;
  el.classList.remove('hidden');
}
