"""UserPromptSubmit hook: block prompts that contain live secrets.

Exit 2 blocks the prompt; stderr tells you which pattern and line matched.
The value is never printed. Redact it and resend.
Scans every string in the hook input, so it does not depend on the exact
field name. Python 3.9 stdlib only.
"""
import json
import re
import sys

PATTERNS = [
    ("private key block", re.compile(
        r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----\s*[A-Za-z0-9+/=]{40,}")),
    ("OpenShift token (sha256~)", re.compile(r"sha256~[A-Za-z0-9_-]{20,}")),
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("AWS secret access key", re.compile(
        r"(?i)aws_secret_access_key\s*[=:]\s*[A-Za-z0-9/+]{40}")),
    ("Bearer/Basic auth header", re.compile(
        r"(?i)\b(?:bearer|basic)\s+[A-Za-z0-9._~+/-]{24,}=*")),
    ("kubeconfig client key/cert data", re.compile(
        r"(?i)client-(?:key|certificate)-data:\s*[A-Za-z0-9+/=]{40,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("Dynatrace token", re.compile(r"\bdt0[a-z]\d{2}\.[A-Z0-9]{20,}\.[A-Z0-9]{40,}")),
    ("GitHub/GitLab token", re.compile(r"\b(?:ghp_|gho_|ghs_|github_pat_|glpat-)[A-Za-z0-9_-]{20,}")),
    ("F5 master key", re.compile(r"f5mku\s+-r\s+[A-Za-z0-9+/=]{16,}")),
    ("password value", re.compile(
        r"(?i)(?<![A-Za-z])(?:password|passwd|pwd)(?![A-Za-z])[\"']?\s*[:=]\s*[\"']?"
        r"(?!PLACEHOLDER_CHANGE_ME|<|\$|\{|\*+|x+\b|redacted|changeme)[^\s\"']{8,}")),
]


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            for s in strings(v):
                yield s
    elif isinstance(obj, list):
        for v in obj:
            for s in strings(v):
                yield s


def scan(text):
    hits = []
    for name, rx in PATTERNS:
        m = rx.search(text)
        if m:
            line = text.count("\n", 0, m.start()) + 1
            hits.append("%s (line %d)" % (name, line))
    return hits


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("BLOCKED by prompt-scan: could not parse hook input; failing closed", file=sys.stderr)
        return 2
    skip = {"session_id", "transcript_path", "cwd", "hook_event_name", "permission_mode"}
    texts = []
    if isinstance(payload, dict):
        for k, v in payload.items():
            if k not in skip:
                texts.extend(strings(v))
    else:
        texts.extend(strings(payload))
    hits = []
    for t in texts:
        hits.extend(scan(t))
    if hits:
        print("BLOCKED by prompt-scan: your message looks like it contains a secret: "
              + "; ".join(hits)
              + ". Redact it (key names, lengths, MATCH/DIFFERENT) and resend. "
                "If it was real, rotate it.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        print("BLOCKED by prompt-scan: hook crashed; failing closed", file=sys.stderr)
        sys.exit(2)
