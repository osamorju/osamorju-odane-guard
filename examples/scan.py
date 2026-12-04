"""Send an email file to a running Odane Guard API and print the verdict.

Usage:  python examples/scan.py examples/phishing_example.eml [http://localhost:8000]
"""
import json
import sys
import urllib.request

path = sys.argv[1] if len(sys.argv) > 1 else "examples/phishing_example.eml"
api = (sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000").rstrip("/")

with open(path, encoding="utf-8", errors="replace") as f:
    payload = json.dumps({"raw_email": f.read(), "include_shap": True}).encode()

req = urllib.request.Request(f"{api}/api/v1/scan", data=payload,
                             headers={"Content-Type": "application/json"})
result = json.load(urllib.request.urlopen(req))

print(f"Verdict:     {result['label']}  (p = {result['phishing_prob']:.3f}, threshold {result['threshold']})")
print(f"Confidence:  {result['confidence']}   Severity: {result['severity']}   Action: {result['action']}")
print("Top reasons (SHAP):")
for f in result["top_features"][:5]:
    print(f"  {f['feature']:<28} {f['shap_value']:+.2f}  -> {f['direction']}")
