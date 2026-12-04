# Odane Guard - front-end

<p align="center">
  <img alt="JavaScript" src="https://img.shields.io/badge/JavaScript-vanilla-F7DF1E?style=flat-square&logo=javascript&logoColor=black">
  <img alt="Office.js" src="https://img.shields.io/badge/Office.js-Outlook_add--in-0078D4?style=flat-square&logo=microsoftoutlook&logoColor=white">
  <img alt="Chart.js" src="https://img.shields.io/badge/Chart.js-dashboard-FF6384?style=flat-square&logo=chartdotjs&logoColor=white">
  <img alt="Node.js" src="https://img.shields.io/badge/Node.js-server.js-339933?style=flat-square&logo=nodedotjs&logoColor=white">
</p>

Outlook add-in and security dashboard for the Odane Guard API (see the back-end README).
Both clients display only values returned by the API; they contain no demo or simulated data.

```
outlook-addin/   manifest.xml, taskpane.html/.js (reads the open email *including its internet
                 headers* on Mailbox 1.8+, so SPF/DKIM/DMARC and routing features are computed),
                 js/api.js (shared API client)
dashboard/       index.html, js/dashboard.js - live KPIs, 24-hour volume, severity breakdown,
                 detection log with filters, SIEM export (CSV/CEF), model results from the
                 training report, global SHAP chart, manual scan. Chart.js is bundled locally.
```

## Run

```bash
# back-end first (port 8000), then:
npm install
npm run certs        # localhost certificates for Office add-ins
npm start            # https://localhost:3000/dashboard/  and  /outlook-addin/taskpane.html
```

Sideload `outlook-addin/manifest.xml` in Outlook (Get Add-ins -> My add-ins -> Add a custom add-in).

API address: defaults to `http://localhost:8000/api/v1`; override with `?api=https://host/api/v1`
on the page URL or by setting `window.ODANE_API_URL`. If the back-end has JWT authentication
enabled, set `window.ODANE_API_TOKEN` or `localStorage.odane_token`.

## Outlook panel

* Verdict, probability and action come from the calibrated XGBoost model (threshold 0.52).
* Random Forest, Logistic Regression and Decision Tree scores are shown as advisory reference
  values; they do not affect the verdict.
* SHAP shows the features that drove this email's score; Block / Quarantine move the message;
  feedback goes to `/api/v1/feedback`.
