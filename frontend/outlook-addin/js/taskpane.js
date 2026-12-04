/**
 * Odane Guard — Outlook Add-in Task Pane Logic
 * Reads the active email, posts it to the backend, and renders results.
 */

/* ── State ────────────────────────────────────────────────────────────────── */
let currentResult    = null;
let currentPredId    = null;
let loadingStepTimer = null;

const LOADING_STEPS = [
  'Reading message headers…',
  'Extracting 47 features…',
  'Scoring with calibrated XGBoost…',
  'Computing SHAP explanation…',
];

/* ── Office.js initialisation ─────────────────────────────────────────────── */
Office.onReady(info => {
  if (info.host === Office.HostType.Outlook) {
    console.log('[OdaneGuard] Outlook add-in ready.');
    // Auto-scan when a new message is selected
    Office.context.mailbox.addHandlerAsync(
      Office.EventType.ItemChanged,
      () => { resetToIdle(); },
    );
  }
});

/* ── UI helpers ───────────────────────────────────────────────────────────── */
function show(id)  { document.getElementById(id).classList.remove('hidden'); }
function hide(id)  { document.getElementById(id).classList.add('hidden'); }

function showState(name) {
  ['idle', 'loading', 'result'].forEach(s => {
    const el = document.getElementById('state-' + s);
    if (el) el.classList.toggle('hidden', s !== name);
  });
}

function resetToIdle() {
  clearInterval(loadingStepTimer);
  currentResult = null;
  currentPredId = null;
  showState('idle');
}

function showToast(msg, duration = 2800) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.remove('hidden');
  setTimeout(() => t.classList.add('hidden'), duration);
}

/* ── Loading animation ────────────────────────────────────────────────────── */
function startLoadingAnimation() {
  showState('loading');
  let step = 0;
  document.getElementById('loading-step').textContent = LOADING_STEPS[0];
  loadingStepTimer = setInterval(() => {
    step = (step + 1) % LOADING_STEPS.length;
    document.getElementById('loading-step').textContent = LOADING_STEPS[step];
  }, 600);
}

/* ── Read active email from Outlook ──────────────────────────────────────── */
function getActiveEmail() {
  return new Promise((resolve, reject) => {
    const item = Office.context.mailbox.item;
    if (!item) return reject(new Error('No email selected.'));

    item.body.getAsync(Office.CoercionType.Text, bodyResult => {
      if (bodyResult.status !== Office.AsyncResultStatus.Succeeded) {
        return reject(new Error('Could not read email body.'));
      }
      const base = {
        subject: item.subject || '',
        sender:  item.from?.emailAddress || '',
        body:    bodyResult.value || '',
        headers: '',
      };
      // Internet headers carry Authentication-Results, Received, Reply-To,
      // Return-Path and X-Mailer, which 12 of the 47 features depend on.
      // Available from Mailbox requirement set 1.8; older clients fall back
      // to a minimal header block and the panel says so.
      if (item.getAllInternetHeadersAsync) {
        item.getAllInternetHeadersAsync(h => {
          if (h.status === Office.AsyncResultStatus.Succeeded) base.headers = h.value || '';
          resolve(base);
        });
      } else {
        resolve(base);
      }
    });
  });
}

/* ── Main scan function ───────────────────────────────────────────────────── */
async function scanEmail() {
  startLoadingAnimation();

  try {
    const email = await getActiveEmail();
    const result = await OdaneAPI.scanParts(email, 'outlook', true);
    result._headersAvailable = !!email.headers;
    clearInterval(loadingStepTimer);

    currentResult = result;
    currentPredId = result.prediction_id;

    renderResult(result);
    showState('result');

  } catch (err) {
    clearInterval(loadingStepTimer);
    showState('idle');
    showToast('⚠ ' + (err.message || 'Scan failed.'), 4000);
    console.error('[OdaneGuard] Scan error:', err);
  }
}

/* ── Render result ────────────────────────────────────────────────────────── */
function renderResult(r) {
  const isPhish = r.label === 'PHISHING';
  const isUncertain = !isPhish && r.phishing_prob >= 0.35;
  const cls = isPhish ? 'phishing' : isUncertain ? 'uncertain' : 'legitimate';

  /* Verdict banner */
  const banner = document.getElementById('verdict-banner');
  banner.className = 'verdict ' + cls;

  const icon = document.getElementById('verdict-icon');
  icon.className = 'verdict-icon ' + cls;
  icon.innerHTML = isPhish
    ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/></svg>'
    : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>';

  const labelEl = document.getElementById('verdict-label');
  labelEl.textContent = r.label;
  labelEl.className   = 'verdict-label ' + cls;

  document.getElementById('verdict-sub').textContent =
    `XGBoost verdict · ${r.confidence} confidence · ${r.severity}` +
    (r._headersAvailable ? '' : ' · headers unavailable (SPF/DKIM/DMARC not checked)');

  const scoreEl = document.getElementById('verdict-score');
  scoreEl.textContent = r.phishing_prob.toFixed(3);
  scoreEl.className   = 'verdict-score ' + cls;

  /* Action chip */
  const chip = document.getElementById('action-chip');
  chip.textContent  = '● ' + r.action;
  chip.className    = 'action-chip ' + r.action;

  document.getElementById('infer-time').textContent =
    `${r.inference_time_ms.toFixed(1)} ms`;

  /* Gauge */
  animateGauge(r.phishing_prob);

  /* Model bars */
  renderModelBars(r);

  /* SHAP features */
  if (r.top_features && r.top_features.length) {
    renderShapFeatures(r.top_features);
  }

  /* Show/hide action buttons based on label */
  document.getElementById('btn-block').style.display      = isPhish ? '' : 'none';  // BLOCK/QUARANTINE offered for PHISHING verdicts
  document.getElementById('btn-quarantine').style.display = isPhish ? '' : 'none';
}

/* ── Gauge animation ──────────────────────────────────────────────────────── */
function animateGauge(prob) {
  const arcLength = 283; // π × r (r=90, semicircle)
  const fill = document.getElementById('gauge-fill');
  const needle = document.getElementById('gauge-needle');
  const probEl = document.getElementById('gauge-prob');

  const target = prob * arcLength;
  const needleAngle = -90 + prob * 180;

  let start = null;
  const duration = 700;
  const startDash = parseFloat(fill.getAttribute('stroke-dasharray')) || 0;

  function step(ts) {
    if (!start) start = ts;
    const progress = Math.min((ts - start) / duration, 1);
    const ease = 1 - Math.pow(1 - progress, 3);
    const current = startDash + (target - startDash) * ease;
    fill.setAttribute('stroke-dasharray', `${current} ${arcLength}`);
    const angle = -90 + (parseFloat(fill.getAttribute('stroke-dasharray')) / arcLength) * 180;
    needle.setAttribute('transform', `rotate(${angle} 100 100)`);
    probEl.textContent = (startDash / arcLength + (prob - startDash / arcLength) * ease).toFixed(3);
    if (progress < 1) requestAnimationFrame(step);
    else { probEl.textContent = prob.toFixed(3); needle.setAttribute('transform', `rotate(${needleAngle} 100 100)`); }
  }
  requestAnimationFrame(step);
}

/* ── Model bars ───────────────────────────────────────────────────────────── */
function renderModelBars(r) {
  // XGBoost decides; the other three are advisory reference scores only.
  const scores = { xgboost: r.xgboost_score, ...r.reference_scores };
  const models = [
    { key: 'xgboost',            label: 'XGBoost ★ (verdict)', primary: true },
    { key: 'random_forest',      label: 'Random Forest' },
    { key: 'logistic_regression', label: 'Log. Regression' },
    { key: 'decision_tree',      label: 'Decision Tree' },
  ];

  const container = document.getElementById('model-bars');
  container.innerHTML = '';

  models.forEach(({ key, label, primary }) => {
    const prob  = scores[key] || 0;
    const pct   = Math.round(prob * 100);
    const color = prob >= 0.5 ? '#f85149' : '#3fb950';

    container.insertAdjacentHTML('beforeend', `
      <div class="model-bar-row">
        <span class="model-bar-name ${primary ? 'primary' : ''}">${label}</span>
        <div class="model-bar-track">
          <div class="model-bar-fill" style="width:${pct}%; background:${color};"></div>
        </div>
        <span class="model-bar-val" style="color:${color}">${prob.toFixed(3)}</span>
      </div>
    `);
  });

  document.getElementById('agree-count').textContent =
    `${r.models_agreeing}/4 agree · reference models are advisory`;
}

/* ── SHAP features ────────────────────────────────────────────────────────── */
function renderShapFeatures(features) {
  const container = document.getElementById('shap-list');
  container.innerHTML = '';

  features = features.filter(f => Math.abs(f.shap_value) > 1e-6).slice(0, 5);
  const maxAbs = Math.max(...features.map(f => Math.abs(f.shap_value)), 0.001);

  features.forEach(f => {
    const isPos = f.shap_value > 0;
    const pct   = Math.round((Math.abs(f.shap_value) / maxAbs) * 100);
    const color = isPos ? '#f85149' : '#3fb950';

    container.insertAdjacentHTML('beforeend', `
      <div class="shap-item">
        <div class="shap-dir ${isPos ? 'pos' : 'neg'}"></div>
        <span class="shap-feat">${f.feature}</span>
        <div class="shap-val-bar">
          <div class="shap-val-fill" style="width:${pct}%; background:${color};"></div>
        </div>
        <span class="shap-num ${isPos ? 'pos' : 'neg'}">${isPos ? '+' : ''}${f.shap_value.toFixed(3)}</span>
      </div>
    `);
  });
}

/* ── Action handlers ──────────────────────────────────────────────────────── */
function takeAction(action) {
  const item = Office.context.mailbox.item;
  if (!item) return;

  if (action === 'block') {
    // Move to Deleted Items
    item.moveAsync('deleteditems', r =>
      showToast(r.status === Office.AsyncResultStatus.Succeeded
        ? '✓ Email blocked and moved to deleted items.'
        : '⚠ Could not move email.'),
    );
  } else if (action === 'quarantine') {
    // Move to Junk / Quarantine folder
    item.moveAsync('junkemail', r =>
      showToast(r.status === Office.AsyncResultStatus.Succeeded
        ? '✓ Email quarantined.'
        : '⚠ Could not quarantine email.'),
    );
  } else {
    showToast('✓ Email cleared as legitimate.');
  }
}

/* ── Feedback ─────────────────────────────────────────────────────────────── */
async function submitFeedback(trueLabel) {
  if (!currentPredId) return;
  try {
    await OdaneAPI.feedback(currentPredId, trueLabel);
    showToast(`✓ Feedback recorded — marked as ${trueLabel.toLowerCase()}.`);
  } catch (err) {
    showToast('⚠ Could not submit feedback.');
  }
}
