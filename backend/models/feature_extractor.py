"""
Odane Guard – Feature Extractor
Extracts the full 47-feature vector from a raw email.

Feature categories (matching thesis Chapter 3):
  Category 1 – Header Features        (12 features)
  Category 2 – Content Features       (11 features)
  Category 3 – URL / Network Features (14 features)
  Category 4 – Linguistic Features    (10 features)
"""

import re
import math
import email
import hashlib
import ipaddress
from email import policy
from email.parser import BytesParser, Parser
from typing import Optional
from urllib.parse import urlparse

import numpy as np

from config import (URGENT_KEYWORDS, SUSPICIOUS_TLDS, FREE_EMAIL_PROVIDERS,
                    URL_SHORTENERS, NEGATIVE_TERMS)


# ════════════════════════════════════════════════════════════════════════════
# Helper utilities
# ════════════════════════════════════════════════════════════════════════════

def _extract_urls(text: str) -> list[str]:
    pattern = re.compile(
        r'https?://[^\s<>"\']+|www\.[^\s<>"\']+',
        re.IGNORECASE,
    )
    return pattern.findall(text or "")


def _entropy(text: str) -> float:
    """Shannon entropy of a string — measures randomness."""
    if not text:
        return 0.0
    freq = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


def _is_ip_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _count_special_chars(text: str) -> int:
    return sum(1 for c in (text or "") if not c.isalnum() and not c.isspace())


def _readability_score(text: str) -> float:
    """
    Simplified Flesch Reading Ease approximation.
    Higher = easier to read (legitimate email tendency).
    """
    if not text:
        return 0.0
    sentences = max(1, len(re.split(r'[.!?]+', text)))
    words     = text.split()
    if not words:
        return 0.0
    syllables = sum(max(1, len(re.findall(r'[aeiouAEIOU]', w))) for w in words)
    score = 206.835 - 1.015 * (len(words) / sentences) - 84.6 * (syllables / len(words))
    return max(0.0, min(100.0, score))


# ════════════════════════════════════════════════════════════════════════════
# Main feature extractor
# ════════════════════════════════════════════════════════════════════════════

class EmailFeatureExtractor:
    """
    Extracts a 47-dimensional feature vector from a raw email.

    Usage:
        extractor = EmailFeatureExtractor()
        features, names = extractor.extract(raw_email_str)
    """

    def __init__(self):
        self.feature_names: list[str] = []

    # ── Public API ────────────────────────────────────────────────────────────

    def extract(self, raw_email: str) -> tuple[np.ndarray, list[str]]:
        """
        Parse a raw email string and return (feature_vector, feature_names).

        Args:
            raw_email: Raw RFC-2822 email string or plain text body.

        Returns:
            Tuple of (numpy array shape (47,), list of 47 feature names).
        """
        msg = self._parse_email(raw_email)
        subject = self._get_subject(msg)
        body    = self._get_body(msg)
        raw_body = self._get_raw_body(msg)
        sender  = msg.get("From", "") or ""
        headers = dict(msg.items())
        urls    = _extract_urls(body) + _extract_urls(subject)

        features = []
        names    = []

        # ── Category 1: Header Features (12) ─────────────────────────────
        h, hn = self._header_features(msg, sender, headers)
        features.extend(h); names.extend(hn)

        # ── Category 2: Content Features (11) ────────────────────────────
        c, cn = self._content_features(subject, body, raw_body)
        features.extend(c); names.extend(cn)

        # ── Category 3: URL / Network Features (14) ──────────────────────
        u, un = self._url_features(urls)
        features.extend(u); names.extend(un)

        # ── Category 4: Linguistic Features (10) ─────────────────────────
        l, ln = self._linguistic_features(subject, body)
        features.extend(l); names.extend(ln)

        self.feature_names = names
        assert len(features) == 47, f"Expected 47 features, got {len(features)}"
        return np.array(features, dtype=np.float32), names

    def extract_batch(self, raw_emails: list[str]) -> np.ndarray:
        """Extract features for a list of emails. Returns array (n, 47)."""
        return np.vstack([self.extract(e)[0] for e in raw_emails])

    # ── Email parsing ─────────────────────────────────────────────────────────

    @staticmethod
    def _parse_email(raw: str):
        try:
            return Parser(policy=policy.default).parsestr(raw)
        except Exception:
            # Fallback: treat as plain body
            msg = email.message_from_string("")
            msg.set_payload(raw)
            return msg

    @staticmethod
    def _get_subject(msg) -> str:
        subj = msg.get("Subject", "") or ""
        return re.sub(r'\s+', ' ', subj).strip()

    @staticmethod
    def _part_text(part) -> str:
        """Decoded text of one MIME part. Base64 / quoted-printable bodies are
        decoded with their declared charset; unencoded bodies are used as-is, so
        characters such as '£' or '•' are not lost or escaped."""
        cte = str(part.get("Content-Transfer-Encoding", "") or "").strip().lower()
        if cte in ("base64", "quoted-printable"):
            try:
                data = part.get_payload(decode=True) or b""
                return data.decode(part.get_content_charset() or "utf-8", errors="ignore")
            except (LookupError, Exception):
                pass
        payload = part.get_payload(decode=False)
        return payload if isinstance(payload, str) else ""

    @classmethod
    def _get_body(cls, msg) -> str:
        # Strip HTML tags for text analysis
        clean = re.sub(r'<[^>]+>', ' ', cls._get_raw_body(msg))
        return re.sub(r'\s+', ' ', clean).strip()

    @classmethod
    def _get_raw_body(cls, msg) -> str:
        """Decoded body text before HTML tags are removed (used by has_html and html_tag_density)."""
        if msg.is_multipart():
            return " ".join(cls._part_text(p) for p in msg.walk()
                            if p.get_content_type() in ("text/plain", "text/html"))
        return cls._part_text(msg)

    # ── Category 1: Header Features (12) ─────────────────────────────────────

    def _header_features(self, msg, sender: str, headers: dict) -> tuple[list, list]:
        features, names = [], []

        # 1. SPF authentication result
        auth_results = msg.get("Authentication-Results", "") or ""
        received_spf = msg.get("Received-SPF", "") or ""
        # "spf=pass" in Authentication-Results, or a Received-SPF header whose
        # result is "pass" (a bare "pass" elsewhere, e.g. "dkim=pass", must not count)
        spf_pass = int(
            "spf=pass" in auth_results.lower().replace(" ", "") or
            received_spf.strip().lower().startswith("pass")
        )
        features.append(spf_pass); names.append("spf_pass")

        # 2. DKIM authentication
        dkim_pass = int("dkim=pass" in auth_results.lower())
        features.append(dkim_pass); names.append("dkim_pass")

        # 3. DMARC authentication
        dmarc_pass = int("dmarc=pass" in auth_results.lower())
        features.append(dmarc_pass); names.append("dmarc_pass")

        # 4. Reply-To differs from From
        reply_to = msg.get("Reply-To", "") or ""
        from_domain  = re.search(r'@([\w.\-]+)', sender)
        reply_domain = re.search(r'@([\w.\-]+)', reply_to)
        reply_mismatch = int(
            bool(from_domain and reply_domain) and
            from_domain.group(1).lower() != reply_domain.group(1).lower()
        )
        features.append(reply_mismatch); names.append("reply_to_mismatch")

        # 5. Sender domain is free email provider
        sender_domain = from_domain.group(1).lower() if from_domain else ""
        is_free = int(sender_domain in FREE_EMAIL_PROVIDERS)
        features.append(is_free); names.append("sender_free_provider")

        # 6. Sender domain length (longer = more suspicious)
        features.append(len(sender_domain)); names.append("sender_domain_length")

        # 7. Number of hops in Received headers
        received_hdrs = msg.get_all("Received") or []
        features.append(len(received_hdrs)); names.append("received_hops")

        # 8. Has X-Mailer header (automated sending)
        has_x_mailer = int("X-Mailer" in headers)
        features.append(has_x_mailer); names.append("has_x_mailer")

        # 9. Sender domain entropy (randomised domains are suspicious)
        domain_entropy = _entropy(sender_domain)
        features.append(round(domain_entropy, 4)); names.append("sender_domain_entropy")

        # 10. Has display name spoofing potential
        # (From header has a friendly name that differs from email domain)
        display_match = re.match(r'"?([^"<]+)"?\s*<', sender)
        display_name = display_match.group(1).strip() if display_match else ""
        has_display_name = int(bool(display_name))
        features.append(has_display_name); names.append("has_display_name")

        # 11. Numeric characters in sender domain (typosquatting)
        num_digits = sum(c.isdigit() for c in sender_domain)
        features.append(num_digits); names.append("sender_domain_digits")

        # 12. Has Return-Path header
        has_return_path = int("Return-Path" in headers)
        features.append(has_return_path); names.append("has_return_path")

        return features, names

    # ── Category 2: Content Features (11) ────────────────────────────────────

    def _content_features(self, subject: str, body: str, raw_body: str = "") -> tuple[list, list]:
        features, names = [], []
        full_text = f"{subject} {body}".lower()

        # 13. Email body character length
        features.append(len(body)); names.append("body_length")

        # 14. Subject line length
        features.append(len(subject)); names.append("subject_length")

        # 15. Urgency keyword count
        urgency_count = sum(
            1 for kw in URGENT_KEYWORDS
            if kw in full_text
        )
        features.append(urgency_count); names.append("urgency_keyword_count")

        # 16. Presence of HTML content
        # (measured on the body before tags are removed; the cleaned body has none left)
        rb = (raw_body or body).lower()
        has_html = int("<html" in rb or "<table" in rb or "<div" in rb or "<a href" in rb)
        features.append(has_html); names.append("has_html")

        # 17. Number of exclamation marks (urgency signal)
        exclamation_count = body.count("!")
        features.append(exclamation_count); names.append("exclamation_count")

        # 18. Number of question marks
        question_count = body.count("?")
        features.append(question_count); names.append("question_count")

        # 19. Presence of currency symbols ($, £, €)
        currency_count = sum(body.count(sym) for sym in ["$", "£", "€", "USD", "GBP"])
        features.append(currency_count); names.append("currency_mentions")

        # 20. Mentions of account/password/login
        account_terms = ["account", "password", "login", "username",
                         "credentials", "sign in", "log in"]
        account_count = sum(1 for t in account_terms if t in full_text)
        features.append(account_count); names.append("account_term_count")

        # 21. Body-to-HTML ratio (highly spammy if mostly HTML boilerplate)
        html_tags = len(re.findall(r'<[^>]+>', raw_body or body))
        words = len(body.split())
        html_ratio = html_tags / max(1, words)
        features.append(round(html_ratio, 4)); names.append("html_tag_density")

        # 22. Word count
        features.append(words); names.append("word_count")

        # 23. Has attachment indicator (phishing often includes malicious attachments)
        has_attachment_mention = int(
            "attachment" in full_text or
            "attached" in full_text or
            "invoice" in full_text
        )
        features.append(has_attachment_mention); names.append("attachment_mentioned")

        return features, names

    # ── Category 3: URL / Network Features (14) ──────────────────────────────

    def _url_features(self, urls: list[str]) -> tuple[list, list]:
        features, names = [], []

        # 24. Total URL count
        features.append(len(urls)); names.append("url_count")

        # 25. Unique domain count
        domains = []
        for u in urls:
            try:
                parsed = urlparse(u if u.startswith("http") else "http://" + u)
                domains.append(parsed.netloc.lower())
            except Exception:
                pass
        unique_domains = len(set(domains))
        features.append(unique_domains); names.append("unique_domain_count")

        # 26. Average URL length
        avg_url_len = np.mean([len(u) for u in urls]) if urls else 0.0
        features.append(round(float(avg_url_len), 2)); names.append("avg_url_length")

        # 27. Max URL length
        max_url_len = max((len(u) for u in urls), default=0)
        features.append(max_url_len); names.append("max_url_length")

        # 28. Count of IP-based URLs (using raw IP instead of domain)
        ip_url_count = sum(
            1 for d in domains
            if _is_ip_address(d.split(":")[0])
        )
        features.append(ip_url_count); names.append("ip_based_url_count")

        # 29. Count of suspicious TLD usage
        suspicious_tld_count = sum(
            1 for u in urls
            if any(u.lower().endswith(tld) or f"{tld}/" in u.lower()
                   for tld in SUSPICIOUS_TLDS)
        )
        features.append(suspicious_tld_count); names.append("suspicious_tld_count")

        # 30. Count of URLs with @ symbol (redirect obfuscation)
        at_url_count = sum(1 for u in urls if "@" in u)
        features.append(at_url_count); names.append("url_at_symbol_count")

        # 31. Count of HTTPS vs HTTP
        https_count = sum(1 for u in urls if u.lower().startswith("https"))
        http_count  = sum(1 for u in urls if u.lower().startswith("http://"))
        features.append(https_count); names.append("https_url_count")
        features.append(http_count);  names.append("http_url_count")

        # 33. Average domain entropy (random-looking domains)
        domain_entropies = [_entropy(d) for d in domains if d]
        avg_domain_entropy = np.mean(domain_entropies) if domain_entropies else 0.0
        features.append(round(float(avg_domain_entropy), 4)); names.append("avg_domain_entropy")

        # 34. URL special character density
        url_text = " ".join(urls)
        special_char_density = (
            _count_special_chars(url_text) / max(1, len(url_text))
        )
        features.append(round(special_char_density, 4)); names.append("url_special_char_density")

        # 35. Presence of URL shorteners
        shorteners = URL_SHORTENERS
        shortener_count = sum(
            1 for u in urls
            if any(s in u.lower() for s in shorteners)
        )
        features.append(shortener_count); names.append("url_shortener_count")

        # 36. URL count > 3 ratio flag
        url_dense = int(len(urls) > 3)
        features.append(url_dense); names.append("url_dense_flag")

        # 37. Max subdomain depth
        max_subdomain_depth = 0
        for d in domains:
            depth = len(d.split(".")) - 1
            if depth > max_subdomain_depth:
                max_subdomain_depth = depth
        features.append(max_subdomain_depth); names.append("max_subdomain_depth")

        return features, names

    # ── Category 4: Linguistic Features (10) ─────────────────────────────────

    def _linguistic_features(self, subject: str, body: str) -> tuple[list, list]:
        features, names = [], []
        full_text = f"{subject} {body}"

        # 38. Readability score (Flesch approximation)
        readability = _readability_score(body)
        features.append(round(readability, 2)); names.append("readability_score")

        # 39. Type-token ratio (vocabulary diversity)
        words = re.findall(r'\b\w+\b', body.lower())
        ttr = len(set(words)) / max(1, len(words))
        features.append(round(ttr, 4)); names.append("type_token_ratio")

        # 40. Average word length
        avg_word_len = np.mean([len(w) for w in words]) if words else 0.0
        features.append(round(float(avg_word_len), 2)); names.append("avg_word_length")

        # 41. Sentence count
        sentences = re.split(r'[.!?]+', body)
        sentence_count = len([s for s in sentences if s.strip()])
        features.append(sentence_count); names.append("sentence_count")

        # 42. Capitalised word ratio (ALL CAPS often indicates urgency).
        # Computed on the original-case body: `words` above is lower-cased, so
        # testing it with isupper() would always give 0.
        cased_words = re.findall(r'\b\w+\b', body)
        caps_words = sum(1 for w in cased_words if w.isupper() and len(w) > 1)
        caps_ratio = caps_words / max(1, len(cased_words))
        features.append(round(caps_ratio, 4)); names.append("caps_word_ratio")

        # 43. First-person pronoun count (phishing is often impersonal)
        first_person = len(re.findall(
            r'\b(I|me|my|myself|we|our|us)\b', full_text, re.IGNORECASE))
        features.append(first_person); names.append("first_person_pronoun_count")

        # 44. Second-person pronoun count ("you", "your" — high in phishing)
        second_person = len(re.findall(
            r'\b(you|your|yourself|yours)\b', full_text, re.IGNORECASE))
        features.append(second_person); names.append("second_person_pronoun_count")

        # 45. Misspelling density (rough heuristic: long non-dictionary tokens)
        long_tokens = [w for w in words if len(w) > 15]
        misspelling_density = len(long_tokens) / max(1, len(words))
        features.append(round(misspelling_density, 4)); names.append("long_token_density")

        # 46. Body entropy (randomised filler text is suspicious)
        body_entropy = _entropy(body[:2000])  # Sample for performance
        features.append(round(body_entropy, 4)); names.append("body_entropy")

        # 47. Sentiment negativity score (fear/threat language)
        negative_terms = NEGATIVE_TERMS
        neg_count = sum(1 for t in negative_terms if t in full_text.lower())
        features.append(neg_count); names.append("negative_sentiment_term_count")

        return features, names
