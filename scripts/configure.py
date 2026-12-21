"""Create a private development configuration exactly once."""

from pathlib import Path
from secrets import token_urlsafe

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if not path.exists():
    example = (root / ".env.example").read_text()
    with path.open("x") as f:
        f.write(example.replace("JWT_SECRET=", "JWT_SECRET=" + token_urlsafe(48), 1))
    path.chmod(0o600)
    print("Created local .env. Keep it private.")
else:
    print("Existing .env preserved.")
