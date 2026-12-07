"""PreToolUse guard for the Bash (and Monitor) tool.

Exit 0 = allow (normal permission rules still apply).
Exit 2 = block; stderr is shown to Claude.
Fails closed on any parse or runtime error. The settings wrapper adds
`|| exit 2` (interpreter or path failure) and onFailure: block (timeout).
Compatible with macOS /usr/bin/python3 (3.9).
"""
import json
import os
import re
import shlex
import sys

HOME = os.path.realpath(os.path.expanduser("~"))
_P = json.load(open(os.path.join(os.path.expanduser("~"), ".claude", "profile.json")))


def _x(p):
    return os.path.realpath(os.path.expanduser(p))

VAULT = _x(_P["docs_root"])
ALLOWED_ROOTS = [_x(_P["repos_root"]), VAULT]
DENIED_UNDER_ROOTS = [os.path.join(VAULT, d) for d in _P["docs_denied"]] + [_x(p) for p in _P["extra_denied"]]
TEMP_ROOTS = ["/tmp", "/private/tmp", "/private/var/folders", "/var/folders"]
DEVICE_PATHS = {"/dev/null", "/dev/stdin", "/dev/stdout", "/dev/stderr"}
BIN_DIRS = ["/bin", "/usr/bin", "/usr/sbin", "/opt/homebrew/bin", "/usr/local/bin",
            os.path.join(HOME, ".local", "bin")]
LEXICAL_EXCEPTIONS = [
    os.path.join(HOME, ".claude", "skills", "docset-audit", "audit.py"),
]

START = r"(?:^|[;&|(`{!]|\$\()\s*"
PREFIX = (
    r"(?:(?:[A-Za-z_][A-Za-z0-9_]*=\S*"
    r"|sudo|command|builtin|exec|nohup|time|nice|caffeinate"
    r"|xargs(?:\s+-\S+)*"
    r"|timeout\s+\S+"
    r"|env(?:\s+-\S+)*)\s+)*"
)
DENIED_TOOLS = (
    r"(?:oc|kubectl|helm|argocd|terraform|tofu|aws|rosa|ocm"
    r"|ansible-playbook|ansible-vault|ansible-galaxy|ansible"
    r"|tmsh|ssh|scp|sftp|rsync|curl|wget|nc|ncat|socat|telnet"
    r"|security|launchctl|crontab|osascript|open)"
)
END = r"(?=\s|$|[;&|)`}])"

FORBIDDEN = [
    (START + PREFIX + r"(?:\S*/)?" + DENIED_TOOLS + END,
     "denied tool (network, credential, live-system, or GUI access)"),
    (START + PREFIX + r"\$\{?[A-Za-z_]", "variable used as command name"),
    (r"\bgit\b[^|;&]*\bpush\b", "git push"),
    (r"--no-verify\b", "--no-verify"),
    (r"\bgit\b[^|;&]*\b(?:reset\s+--hard|commit\s+--amend|filter-branch|filter-repo)\b",
     "destructive git"),
    (r"\bgit\b[^|;&]*\bclean\s+-[a-z]*f", "git clean -f"),
    (r"\bgit\b[^|;&]*(?:--force\b|\s-f\b)", "git --force"),
    (r"\bgit\b[^|;&]*\b(?:config|remote\s+(?:add|set-url|remove|rename))\b",
     "git config/remote change"),
    (r"\bgit\b[^|;&]*--output(?:=|\s)", "git --output writes a file"),
    (r"(?-i:\bgit\s+(?:-C\s+\S+\s+|--no-pager\s+)*(?:-c\s|-c\S|--config-env|--exec-path|--git-dir|--work-tree))",
     "git global option that injects config or redirects the repo"),
    (r"\bgh\s+(?:pr\s+(?:create|merge)|repo|release|gist|secret|variable|workflow|auth|api)\b",
     "gh write op"),
    (r"(?:^|[\s;&|(])sudo\b", "sudo"),
    (r"(?:^|[\s;&|(])(?:su|doas)(?:\s|$)", "privilege escalation"),
    (r"\bchmod\s+(?:-[a-zA-Z]+\s+)*(?:777|a\+rwx|[ugo]*\+s)\b", "unsafe chmod"),
    (START + r"(?:printenv|env|set|export\s+-p)\s*(?:$|[|>;&)])", "environment dump"),
    (r"NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*0", "TLS verification disabled"),
    (r"--insecure(?:-skip-tls-verify)?\b", "TLS verification disabled"),
    (r"--no-check-certificate\b", "TLS verification disabled"),
    (r"sslVerify\s*=\s*false|GIT_SSL_NO_VERIFY", "TLS verification disabled"),
    (r"\bfind\b[^|;&]*\s-(?:exec|execdir|ok|okdir|delete|fprint\w*|fls)\b",
     "find with exec/delete/write action"),
    (r"\bsed\b[^|;&]*\s-[A-Za-z]*i", "sed in-place edit (use the Edit tool)"),
    (r"\bsed\b[^|;&]*'(?:[^']*[;\s{}/])?[wW]\s+[^']+'", "sed w command writes a file"),
    (START + PREFIX + r"tee" + END, "tee writes files (use the Write tool)"),
    (r"(?-i:\bsort\b[^|;&]*\s(?:-[A-Za-z]*o|--output)\b)", "sort -o writes a file"),
    (r"\buniq\b(?:\s+-[A-Za-z-]+(?:\s+\d+)?)*\s+(?!-)[^\s|;&<>]+\s+(?!-)[^\s|;&<>]+",
     "uniq with an output file operand"),
    (r"(?-i:\btree\b[^|;&]*\s-o\b)", "tree -o writes a file"),
    (r"\byq\b[^|;&]*\s(?:-i\b|--inplace\b)", "yq in-place edit"),
    (r"\bansible-lint\b[^|;&]*\s--(?:fix|write)\b", "ansible-lint rewrites files"),
    (r"\b[gnm]?awk\b[^|;&]*(?:system\s*\(|print[^|;&']*>|\|\s*getline)",
     "awk system()/file write"),
]

WRAPPERS = [
    r"\beval\b",
    r"\b(?:ba|z|k|da|fi)?sh\s+(?:-[A-Za-z]+\s+)*-[A-Za-z]*c\b",
    r"\b(?:python|python3|perl|ruby|node|osascript)\s+(?:-[A-Za-z]+\s+)*-[A-Za-z]*[ce]\b",
    r"\bbase64\s+(?:-\S+\s+)*(?:-d|-D|--decode)\b",
    START + r"(?:source|\.)\s+\S",
]

XARGS_SAFE = {"grep", "egrep", "fgrep", "wc", "cat", "head", "tail", "ls", "stat", "file",
              "yamllint", "shellcheck", "ruff", "kubeconform", "basename", "dirname",
              "echo", "printf", "sort", "uniq", "jq"}
XARGS_RE = re.compile(r"\bxargs((?:\s+-[A-Za-z]+(?:\s+(?!-)\S+)?)*)\s+([^\s;&|)]+)")


def block(reason):
    print("BLOCKED by guard-bash: " + reason, file=sys.stderr)
    sys.exit(2)


def _under(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def path_allowed(real, lexical):
    if real in DEVICE_PATHS or lexical in DEVICE_PATHS:
        return True
    if lexical in LEXICAL_EXCEPTIONS:
        return True
    for d in DENIED_UNDER_ROOTS:
        if _under(real, d) or _under(lexical, d):
            return False
    for r in ALLOWED_ROOTS + TEMP_ROOTS:
        if _under(real, r):
            return True
    tmpdir = os.environ.get("TMPDIR")
    if tmpdir and _under(real, os.path.realpath(tmpdir)):
        return True
    if os.path.isfile(real) and os.access(real, os.X_OK):
        for b in BIN_DIRS:
            if _under(lexical, b) or _under(real, os.path.realpath(b)):
                return True
    return False


def expand(token, cwd):
    """Return (lexical, real) absolute paths for a path-like token, or None."""
    t = token
    for var in ("${HOME}", "$HOME"):
        if t.startswith(var):
            t = HOME + t[len(var):]
    for var in ("${TMPDIR}", "$TMPDIR"):
        if t.startswith(var):
            t = os.environ.get("TMPDIR", "/tmp") + t[len(var):]
    if t.startswith("$"):
        return "unresolvable"
    if t.startswith("~"):
        if not (t == "~" or t.startswith("~/")):
            return "unresolvable"
        t = HOME + t[1:]
    is_abs = t.startswith("/")
    has_parent = t == ".." or t.startswith("../") or "/../" in t or t.endswith("/..")
    if not is_abs and not has_parent:
        return None
    if any(ch in t for ch in "*?["):
        t = re.split(r"[*?\[]", t, 1)[0] or "/"
        t = t if t.endswith("/") else os.path.dirname(t)
    absolute = t if is_abs else os.path.join(cwd, t)
    lexical = os.path.normpath(absolute)
    real = os.path.realpath(lexical)
    if is_abs and not os.path.exists(lexical):
        parent = os.path.dirname(lexical)
        if not os.path.isdir(parent):
            return None
    return lexical, real


def tokenize(cmd):
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>")
        lex.whitespace_split = True
        lex.commenters = ""
        return list(lex)
    except ValueError:
        block("could not tokenize command; failing closed")


def check_redirects(tokens):
    for i, tok in enumerate(tokens):
        if tok and set(tok) <= set("<>&|") and ">" in tok:
            if tok.endswith("&") or ">&" in tok:
                continue
            nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
            if nxt in DEVICE_PATHS or nxt.startswith("&"):
                continue
            block("output redirection to '%s'; write files with the Write/Edit tools" % nxt)


def path_tokens(cmd):
    tokens = tokenize(cmd)
    check_redirects(tokens)
    out = []
    for tok in tokens:
        if not tok or all(c in ";&|()<>" for c in tok):
            continue
        if tok.startswith("-") and "=" in tok:
            tok = tok.split("=", 1)[1]
        elif "=" in tok and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            tok = tok.split("=", 1)[1]
        if tok.startswith(("http://", "https://", "git@", "ssh://")):
            continue
        out.append(tok)
    return out


def check_paths(cmd, cwd):
    for tok in path_tokens(cmd):
        res = expand(tok, cwd)
        if res is None:
            continue
        if res == "unresolvable":
            block("path '%s' cannot be resolved; use a literal path under ~/work or the Obsidian vault" % tok)
        lexical, real = res
        if not path_allowed(real, lexical):
            block("path '%s' resolves outside ~/work and the Obsidian vault (or into a denied path)" % tok)


def check_xargs(flat):
    for m in XARGS_RE.finditer(flat):
        target = os.path.basename(m.group(2))
        if target not in XARGS_SAFE:
            block("xargs may only feed read-only commands (%s); got '%s'"
                  % (", ".join(sorted(XARGS_SAFE)), target))


def check(cmd, cwd):
    flat = re.sub(r"[\r\n]+", " ; ", cmd)
    flat = " ".join(flat.split())
    for pattern, label in FORBIDDEN:
        if re.search(pattern, flat, re.IGNORECASE):
            block(label)
    for pattern in WRAPPERS:
        if re.search(pattern, flat, re.IGNORECASE):
            block("shell wrapper or indirect execution defeats permission matching. "
                  "Run the command directly.")
    check_xargs(flat)
    check_paths(flat, cwd)


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        block("could not parse hook input; failing closed")
    if not isinstance(payload, dict):
        block("unexpected hook input; failing closed")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        block("missing tool_input; failing closed")
    cmd = tool_input.get("command", "")
    if not isinstance(cmd, str):
        block("non-string command; failing closed")
    if not cmd.strip():
        sys.exit(0)
    cwd = payload.get("cwd") or os.getcwd()
    if not isinstance(cwd, str):
        block("non-string cwd; failing closed")
    cwd = os.path.realpath(os.path.expanduser(cwd))
    check(cmd, cwd)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        block("hook crashed; failing closed")
