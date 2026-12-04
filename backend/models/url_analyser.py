"""
Odane Guard - URL and Domain Analyser (thesis Sections 5.3.1-5.3.2)

Standalone assessment of a URL or domain, used by GET /api/v1/domain/{domain}
and by the live tester's URL scanner. It returns:

  * structural URL features and a rule-based structural risk score
    (typosquatting, punycode/homograph, raw-IP hosts, suspicious TLDs,
    shorteners, '@' redirection, explicit HTTP, entropy, depth ...)
  * DNS resolution (A records) and reverse DNS (PTR)
  * TLS certificate details for HTTPS hosts (issuer, validity, self-signed)
  * IP geolocation and ASN (MaxMind GeoIP2 database if configured,
    otherwise the ipwho.is web service)
  * threat-intelligence verdicts from VirusTotal, URLhaus and AbuseIPDB
    (API keys required) and urlscan.io (public search; key optional)

The structural score is a transparent weighted rule set, not a trained model;
it is reported separately from the XGBoost email verdict.
"""

from __future__ import annotations

import ipaddress
import json
import math
import socket
import ssl
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (SUSPICIOUS_TLDS, URL_SHORTENERS, GEOIP_DB_PATH, GEO_FALLBACK_URL,
                    VIRUSTOTAL_API_KEY, URLHAUS_AUTH_KEY, URLSCAN_API_KEY, ABUSEIPDB_API_KEY,
                    NETWORK_TIMEOUT_S)

TRUSTED_TLDS = [".com", ".co.uk", ".org", ".gov", ".edu", ".net", ".ac.uk",
                ".gov.uk", ".nhs.uk", ".mil", ".io", ".co"]
BRANDS = ["paypal", "amazon", "google", "microsoft", "apple", "barclays",
          "lloyds", "hsbc", "natwest", "halifax", "santander", "netflix", "facebook"]
TYPOSQUAT_PATTERNS = ["paypa1", "amaz0n", "g00gle", "micros0ft", "app1e", "faceb00k",
                      "rnicrosoft", "arnazon", "barc1ays", "11oyds"]
LOGIN_WORDS = ["login", "signin", "sign-in", "verify", "secure", "auth", "password", "account"]
# Latin look-alikes from other scripts used in homograph attacks
CONFUSABLE_SCRIPTS = ("CYRILLIC", "GREEK", "ARMENIAN")


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for c in s:
        freq[c] = freq.get(c, 0) + 1
    n = len(s)
    return -sum(v / n * math.log2(v / n) for v in freq.values())


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def _registered_domain(host: str) -> str:
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in ("co.uk", "ac.uk", "gov.uk", "org.uk", "nhs.uk", "com.au"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


# ---------------------------------------------------------------------------
# 1. Structural features and rule-based risk score
# ---------------------------------------------------------------------------
def structural_features(raw: str) -> dict:
    text = raw.strip()
    had_scheme = text.lower().startswith(("http://", "https://"))
    parsed = urllib.parse.urlparse(text if had_scheme else "https://" + text)
    host = (parsed.hostname or "").lower()
    try:
        ascii_host = host.encode("idna").decode("ascii") if host else ""
    except UnicodeError:
        ascii_host = host
    tld = "." + host.split(".")[-1] if "." in host else ""
    domain = _registered_domain(host)
    full = text.lower()
    non_ascii = [c for c in host if ord(c) > 127]
    confusable = any(any(s in unicodedata.name(c, "") for s in CONFUSABLE_SCRIPTS) for c in non_ascii)
    is_puny = "xn--" in ascii_host

    f = {
        "protocol": parsed.scheme + ":" if had_scheme else "not specified",
        "is_https": parsed.scheme == "https" if had_scheme else False,
        "explicit_http": had_scheme and parsed.scheme == "http",
        "host": host,
        "registered_domain": domain,
        "tld": tld,
        "url_length": len(text),
        "host_length": len(host),
        "path_length": len(parsed.path or ""),
        "query_length": len(parsed.query or ""),
        "query_param_count": len(urllib.parse.parse_qsl(parsed.query)) if parsed.query else 0,
        "dot_count": host.count("."),
        "hyphen_count": host.count("-"),
        "digit_count": sum(c.isdigit() for c in host),
        "subdomain_depth": max(0, len(host.split(".")) - len(domain.split("."))),
        "is_ip_address": _is_ip(host),
        "has_at_symbol": "@" in (parsed.netloc or ""),
        "suspicious_tld": tld in SUSPICIOUS_TLDS,
        "trusted_tld": any(host.endswith(t) for t in TRUSTED_TLDS),
        "is_shortener": any(s in host for s in URL_SHORTENERS),
        "domain_entropy": round(_entropy(domain), 3),
        "host_entropy": round(_entropy(host), 3),
        "punycode": is_puny,
        "homograph_characters": confusable,
        "typosquat_pattern": any(p in full for p in TYPOSQUAT_PATTERNS),
        "brand_keyword": any(b in full for b in BRANDS),
        "brand_in_subdomain_or_path": any(b in full for b in BRANDS) and not any(domain.startswith(b + ".") for b in BRANDS),
        "login_keyword": any(w in full for w in LOGIN_WORDS),
    }
    return f


# weights of the transparent structural rule set
RULES = [
    ("explicit_http",              0.28, "Explicit HTTP (unencrypted)"),
    ("suspicious_tld",             0.42, "Suspicious top-level domain"),
    ("is_ip_address",              0.48, "Raw IP address used as host"),
    ("is_shortener",               0.32, "URL shortener hides destination"),
    ("typosquat_pattern",          0.55, "Typosquatting pattern"),
    ("punycode",                   0.40, "Punycode (internationalised) host"),
    ("homograph_characters",       0.45, "Look-alike characters from another script"),
    ("has_at_symbol",              0.32, "'@' in URL authority (redirection)"),
    ("brand_in_subdomain_or_path", 0.20, "Brand name outside the registered domain"),
]


def structural_score(f: dict) -> tuple[float, list[dict]]:
    r, inds = 0.0, []
    for key, w, label in RULES:
        if f.get(key):
            r += w; inds.append({"indicator": label, "weight": w, "direction": "risk"})
    extra = [
        (f["host_length"] > 35, 0.12, "Long host name"),
        (f["hyphen_count"] > 2, 0.12, "Many hyphens in host"),
        (f["digit_count"] > 3 and not f["trusted_tld"], 0.10, "Many digits in host"),
        (f["subdomain_depth"] > 3, 0.14, "Deep subdomain nesting"),
        (f["domain_entropy"] > 3.8, 0.16, "High-entropy (random-looking) domain"),
        (f["query_param_count"] > 5, 0.08, "Many query parameters"),
        (f["explicit_http"] and f["login_keyword"] and f["brand_keyword"], 0.25, "Brand + login words over HTTP"),
    ]
    for cond, w, label in extra:
        if cond:
            r += w; inds.append({"indicator": label, "weight": w, "direction": "risk"})
    safe = [
        (f["trusted_tld"], -0.12, "Commonly trusted TLD"),
        (f["is_https"] and not f["suspicious_tld"], -0.08, "HTTPS"),
        (f["domain_entropy"] < 3.2 and not f["suspicious_tld"], -0.05, "Natural-looking domain"),
    ]
    for cond, w, label in safe:
        if cond:
            r += w; inds.append({"indicator": label, "weight": w, "direction": "safe"})
    prob = 1 / (1 + math.exp(-(r * 2.5 - 0.5)))
    return round(min(0.99, max(0.01, prob)), 4), inds


# ---------------------------------------------------------------------------
# 2. Network context: DNS, reverse DNS, TLS certificate, geolocation
# ---------------------------------------------------------------------------
def resolve(host: str) -> dict:
    out = {"a_records": [], "reverse_dns": None, "error": None}
    if not host:
        out["error"] = "no host"
        return out
    try:
        if _is_ip(host):
            ips = [host.strip("[]")]
        else:
            infos = socket.getaddrinfo(host, None, socket.AF_INET)
            ips = sorted({i[4][0] for i in infos})
        out["a_records"] = ips
        if ips:
            try:
                out["reverse_dns"] = socket.gethostbyaddr(ips[0])[0]
            except (socket.herror, socket.gaierror, OSError):
                out["reverse_dns"] = None
    except (socket.gaierror, OSError) as e:
        out["error"] = f"DNS resolution failed: {e}"
    return out


def tls_certificate(host: str, port: int = 443) -> Optional[dict]:
    if not host or _is_ip(host):
        return None
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=NETWORK_TIMEOUT_S) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as s:
                cert = s.getpeercert()
        issuer = dict(x[0] for x in cert.get("issuer", ()))
        subject = dict(x[0] for x in cert.get("subject", ()))
        nb = datetime.strptime(cert["notBefore"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        na = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        return {
            "valid": True,
            "issuer": issuer.get("organizationName") or issuer.get("commonName"),
            "subject": subject.get("commonName"),
            "not_before": nb.isoformat(), "not_after": na.isoformat(),
            "certificate_age_days": (now - nb).days,
            "days_to_expiry": (na - now).days,
            "san_count": len(cert.get("subjectAltName", ())),
            "self_signed": issuer == subject,
        }
    except ssl.SSLCertVerificationError as e:
        return {"valid": False, "error": f"certificate verification failed: {e.verify_message}"}
    except (OSError, ssl.SSLError, ValueError) as e:
        return {"valid": None, "error": f"no TLS handshake: {e.__class__.__name__}"}


def _http_json(url: str, data: Optional[bytes] = None, headers: Optional[dict] = None) -> Optional[dict]:
    req = urllib.request.Request(url, data=data, headers=headers or {"User-Agent": "OdaneGuard/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=NETWORK_TIMEOUT_S) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def geolocate(ip: str) -> dict:
    if not ip:
        return {"source": None}
    if GEOIP_DB_PATH:
        try:
            import geoip2.database  # optional dependency
            with geoip2.database.Reader(GEOIP_DB_PATH) as rd:
                c = rd.city(ip)
                return {"source": "MaxMind GeoIP2", "country": c.country.name,
                        "country_code": c.country.iso_code, "city": c.city.name,
                        "region": c.subdivisions.most_specific.name,
                        "latitude": c.location.latitude, "longitude": c.location.longitude,
                        "timezone": c.location.time_zone, "isp": None, "asn": None}
        except Exception as e:
            pass
    d = _http_json(GEO_FALLBACK_URL.format(ip=ip))
    if d and d.get("success", True) and d.get("country"):
        conn = d.get("connection") or {}
        return {"source": "ipwho.is", "country": d.get("country"), "country_code": d.get("country_code"),
                "city": d.get("city"), "region": d.get("region"),
                "latitude": d.get("latitude"), "longitude": d.get("longitude"),
                "timezone": (d.get("timezone") or {}).get("id"),
                "isp": conn.get("isp") or conn.get("org"),
                "asn": f"AS{conn['asn']}" if conn.get("asn") else None}
    return {"source": None, "error": "geolocation unavailable"}


# ---------------------------------------------------------------------------
# 3. Threat intelligence (optional, configured by API keys)
# ---------------------------------------------------------------------------
def intel_links(url: str, host: str, ip: Optional[str]) -> dict:
    """Public pages where an analyst can see each service's verdict (no key needed)."""
    q = urllib.parse.quote
    return {
        "virustotal": f"https://www.virustotal.com/gui/search/{q(q(url, safe=''), safe='')}",
        "urlscan": f"https://urlscan.io/search/#{q('domain:' + host)}",
        "urlhaus": f"https://urlhaus.abuse.ch/browse.php?search={q(host)}",
        "abuseipdb": f"https://www.abuseipdb.com/check/{q(ip or host)}",
        # no public API for these two (Broadcom: none; Sucuri: paid only) - link to their result pages
        "symantec": f"https://sitereview.bluecoat.com/sitereview.jsp?url={q(url, safe='')}",
        "sucuri": f"https://sitecheck.sucuri.net/results/{q(host)}",
    }


def _urlhaus(host: str) -> dict:
    if not URLHAUS_AUTH_KEY:
        return {"configured": False}
    d = _http_json("https://urlhaus-api.abuse.ch/v1/host/",
                   data=urllib.parse.urlencode({"host": host}).encode(),
                   headers={"Auth-Key": URLHAUS_AUTH_KEY, "User-Agent": "OdaneGuard/1.0"})
    if not d:
        return {"error": "unavailable"}
    listed = d.get("query_status") == "ok"
    online = sum(1 for u in d.get("urls") or [] if u.get("url_status") == "online")
    return {"listed": listed, "url_count": int(d.get("url_count") or 0) if listed else 0, "online_urls": online,
            "verdict": "malicious" if listed else "not listed",
            "summary": (f"{d.get('url_count')} malware URLs on this host ({online} online)" if listed
                        else "host not in the URLhaus malware-URL database")}


def _virustotal(host: str) -> dict:
    if not VIRUSTOTAL_API_KEY:
        return {"configured": False}
    d = _http_json(f"https://www.virustotal.com/api/v3/domains/{urllib.parse.quote(host)}",
                   headers={"x-apikey": VIRUSTOTAL_API_KEY, "User-Agent": "OdaneGuard/1.0"})
    if not d or "data" not in d:
        return {"error": "unavailable"}
    a = d["data"].get("attributes", {})
    st = a.get("last_analysis_stats", {})
    mal, sus = st.get("malicious", 0), st.get("suspicious", 0)
    engines = sum(v for v in st.values() if isinstance(v, int))
    return {"malicious": mal, "suspicious": sus, "harmless": st.get("harmless", 0),
            "undetected": st.get("undetected", 0), "engines": engines, "reputation": a.get("reputation"),
            "verdict": "malicious" if mal else "suspicious" if sus else "clean",
            "summary": f"{mal} malicious, {sus} suspicious of {engines} engines"}


def _urlscan(host: str) -> dict:
    """Public scan history from urlscan.io search (works without a key; a key raises the quota)."""
    hdr = {"User-Agent": "OdaneGuard/1.0"}
    if URLSCAN_API_KEY:
        hdr["API-Key"] = URLSCAN_API_KEY
    d = _http_json(f"https://urlscan.io/api/v1/search/?q={urllib.parse.quote('domain:' + host)}&size=20", headers=hdr)
    if d is None:
        return {"error": "unavailable (rate limit or network)"}
    res = d.get("results") or []
    if not res:
        return {"scans": 0, "verdict": "not found", "summary": "no public scans of this domain"}
    def _mal(r):
        v = r.get("verdicts") or {}
        return bool(v.get("malicious") or (v.get("overall") or {}).get("malicious"))
    mal = sum(1 for r in res if _mal(r))
    last = res[0]
    return {"scans": int(d.get("total") or len(res)), "malicious_scans": mal, "examined": len(res),
            "last_scan": (last.get("task") or {}).get("time"),
            "last_result": f"https://urlscan.io/result/{last.get('_id')}/" if last.get("_id") else None,
            "screenshot": last.get("screenshot"),
            "verdict": "malicious" if mal else "no malicious verdicts",
            "summary": f"{mal} of the latest {len(res)} public scans marked malicious"}


def _abuseipdb(ip: Optional[str]) -> dict:
    if not ABUSEIPDB_API_KEY:
        return {"configured": False}
    if not ip:
        return {"error": "no IP address"}
    d = _http_json(f"https://api.abuseipdb.com/api/v2/check?ipAddress={urllib.parse.quote(ip)}&maxAgeInDays=90",
                   headers={"Key": ABUSEIPDB_API_KEY, "Accept": "application/json", "User-Agent": "OdaneGuard/1.0"})
    if not d or "data" not in d:
        return {"error": "unavailable"}
    a = d["data"]
    score = int(a.get("abuseConfidenceScore") or 0)
    return {"ip": ip, "abuse_confidence": score, "total_reports": a.get("totalReports", 0),
            "distinct_reporters": a.get("numDistinctUsers", 0), "last_reported": a.get("lastReportedAt"),
            "usage_type": a.get("usageType"), "is_tor": a.get("isTor"), "is_whitelisted": a.get("isWhitelisted"),
            "verdict": "malicious" if score >= 50 else "suspicious" if score >= 10 else "clean",
            "summary": f"abuse confidence {score}% from {a.get('totalReports', 0)} reports (90 days)"}


def threat_intel(url: str, host: str, ip: Optional[str] = None) -> dict:
    """VirusTotal, URLhaus, urlscan.io and AbuseIPDB, queried in parallel."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        jobs = {"virustotal": ex.submit(_virustotal, host), "urlscan": ex.submit(_urlscan, host),
                "urlhaus": ex.submit(_urlhaus, host), "abuseipdb": ex.submit(_abuseipdb, ip)}
        out = {k: f.result() for k, f in jobs.items()}
    for k, link in intel_links(url, host, ip).items():
        out.setdefault(k, {"link_only": True})["link"] = link
    return out


def reputation_flag(ti: dict) -> Optional[bool]:
    """True if any source that answered reports the host or its IP as malicious."""
    flags = [v.get("verdict") == "malicious" for v in ti.values()
             if isinstance(v, dict) and v.get("verdict") and v.get("verdict") != "not found"]
    return any(flags) if flags else None


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def analyse(raw_url: str, network: bool = True) -> dict:
    f = structural_features(raw_url)
    score, inds = structural_score(f)
    result = {
        "input": raw_url,
        "structural_features": f,
        "structural_risk_score": score,
        "structural_verdict": "SUSPICIOUS" if score >= 0.5 else "UNCERTAIN" if score >= 0.35 else "LIKELY SAFE",
        "indicators": inds,
        "scoring_method": "transparent rule-based structural score (not the XGBoost email model)",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if network:
        dns = resolve(f["host"])
        ip = dns["a_records"][0] if dns["a_records"] else None
        ti = threat_intel(raw_url, f["host"], ip)
        result.update({
            "dns": dns,
            "tls_certificate": tls_certificate(f["host"]) if f["is_https"] or f["protocol"] == "not specified" else None,
            "geolocation": geolocate(ip) if ip else {"source": None, "error": "no IP"},
            "threat_intelligence": ti,
            "known_malicious": reputation_flag(ti),
        })
        cert = result["tls_certificate"]
        if cert and cert.get("valid") is False:
            result["indicators"].append({"indicator": "Invalid or untrusted TLS certificate", "weight": 0.2, "direction": "risk"})
        if result["known_malicious"]:
            result["indicators"].append({"indicator": "Listed by threat intelligence", "weight": None, "direction": "risk"})
    return result
