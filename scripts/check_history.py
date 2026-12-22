"""Conservative file and credential checks for every reachable Git blob. Prints no values."""

import re
import subprocess
from pathlib import PurePosixPath


def git(*args):
    return subprocess.check_output(["git", *args])


def check():
    forbidden = re.compile(
        r"(?i)(\.env(?!\.example$)|\.(zip|xz|b64|pem|p12|pfx|sqlite3?|db|key|bundle|har)$|^data/(?!\.gitkeep)|(^|/)(restaurants|intents|dishes)\.(csv|json)$)"
    )
    markers = [
        rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----",
        rb"\b(?:github_pat_|gh[pousr]_|gsk_|sk-(?:proj-)?|AIza)[A-Za-z0-9_\-]{20,}",
        rb"\beyJ[0-9A-Za-z_-]{10,}\.[0-9A-Za-z_-]{5,}\.[0-9A-Za-z_-]{10,}",
        rb"\bAKIA[0-9A-Z]{16}\b",
        rb"https?://[^\s/]+:[^\s/]+@",
        rb"""(?im)^\s*(?:password|jwt_secret|api_key|gemini_api_key|groq_api_key)\s*=\s*["'][^"'\r\n]{5,}["']""",
        rb"(?im)^(?:JWT_SECRET|GROQ_API_KEY|GEMINI_API_KEY|TWIGGY_CATALOGUE_XZ)=[^\s]{8,}$",
    ]
    seen = set()
    failed = set()
    for commit in git("rev-list", "--all").splitlines():
        for entry in git("ls-tree", "-r", "-z", commit).split(b"\0"):
            if not entry:
                continue
            spec, raw = entry.split(b"\t", 1)
            path = str(PurePosixPath(raw.decode()))
            digest = spec.split()[-1]
            if forbidden.search(path) and path != ".env.example":
                failed.add(path)
            if digest not in seen:
                seen.add(digest)
                data = git("cat-file", "blob", digest)
                if any(re.search(pattern, data) for pattern in markers):
                    failed.add(path)
    if failed:
        raise SystemExit("Review flagged files: " + ", ".join(sorted(failed)))
    print(
        "No matching sensitive paths or credential patterns in",
        len(seen),
        "reachable blobs.",
    )


if __name__ == "__main__":
    check()
