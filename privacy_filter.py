"""Conservative offline screening; not a general DLP or secret detector."""
import re
import unicodedata

PATTERNS = tuple(re.compile(p,re.I) for p in (
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16})\b",
    r"\bBearer\s+[A-Za-z0-9._~+/-]{12,}",
    r"\b(?:password|passwd|api[_ -]?key|access[_ -]?token|client[_ -]?secret)\s*[:=]\s*['\"]?[^\s'\"]{4,}",
    r"[A-Za-z][A-Za-z0-9+.-]*://[^\s/@:]+:[^\s/@]+@",
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
))
def reject_sensitive(text):
    normalized=unicodedata.normalize("NFKC",text)
    if any(p.search(normalized) for p in PATTERNS):
        raise ValueError("potential sensitive data")
