"""Reject likely credentials in staged files without printing their values."""
import argparse
import pathlib
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args])


def sensitive_path(name):
    path = pathlib.PurePosixPath(name)
    base = path.name.lower()
    if base.endswith((".example", ".template")):
        return False
    return (
        base == ".env" or base.startswith(".env.")
        or base.startswith(".dev.vars")
        or base in {"id_rsa", "id_ed25519", "credentials.json", "secrets.json", "secrets.yml", "secrets.yaml"}
        or base.endswith((".pem", ".key", ".p12", ".pfx"))
        or (base.startswith("service-account") and base.endswith(".json"))
        or any(part in {".aws", ".ssh"} for part in path.parts)
    )


PATTERNS = {
    "private key": rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----",
    "GitHub token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b",
    "OpenAI key": rb"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}",
    "AWS access key": rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "Google API key": rb"\bAIza[0-9A-Za-z_-]{35}\b",
    "Slack token": rb"\bxox[baprs]-[A-Za-z0-9-]{15,}",
    "Stripe live key": rb"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}",
    "embedded URL password": rb"[a-z]+://[^\s/:@]+:[^\s/@]{4,}@",
    "credential assignment": rb'''(?i)(?:api[_-]?key|api[_-]?token|access[_-]?token|client[_-]?secret|password|passwd|secret[_-]?key|aws_secret_access_key)["']?\s*[:=]\s*["']([^\s"']{8,})["']''',
}


def findings(name, content):
    results = []
    if sensitive_path(name):
        results.append(f"{name}: credential filename is not allowed")
    if b"\0" not in content:
        for label, pattern in PATTERNS.items():
            for match in re.finditer(pattern, content):
                line = content[:match.start()].count(b"\n") + 1
                results.append(f"{name}:{line}: possible {label}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Scan all tracked files instead of staged changes")
    args = parser.parse_args()
    command = ("ls-files", "-z") if args.all else ("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    names = git(*command).decode("utf-8").split("\0")
    errors = []
    for name in filter(None, names):
        content = git("show", ":" + name)
        errors.extend(findings(name, content))
    if errors:
        print("Credential check blocked the commit:\n" + "\n".join(errors), file=sys.stderr)
        print("Remove credentials from staged files; use environment variables or ignored local files.", file=sys.stderr)
        return 1
    print("Credential check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
