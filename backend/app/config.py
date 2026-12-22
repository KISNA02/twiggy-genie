import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
get = os.getenv
PREVIEW = get("APP_ENV") == "preview"
PROD = PREVIEW or get("APP_ENV") == "production"
# One disposable preview worker owns its own key. The key stays in memory
# and old tokens expire on restart, alongside the temporary SQLite store.
SECRET = secrets.token_urlsafe(48) if PREVIEW else get("JWT_SECRET")
if not SECRET and not PROD:
    SECRET = secrets.token_urlsafe(48)
if not SECRET or len(SECRET) < 32:
    raise RuntimeError("Set JWT_SECRET to a random value of at least 32 characters.")
DATABASE = get("DATABASE_URL", "sqlite:///./twiggy.db")
DATA = ROOT / get("DATA_DIR", "data")
ENABLE_EVAL = get("ENABLE_EVAL", "false").lower() == "true"
SPEED = float(get("DELIVERY_KMH", 30))
TTL = int(get("CONFIRM_TTL", 300))
TIMES = list(map(int, get("STATUS_SECONDS", "0,5,15,35,60").split(",")))
if (
    SPEED <= 0
    or TTL <= 0
    or len(TIMES) != 5
    or sorted(set(TIMES)) != TIMES
    or TIMES[0] != 0
):
    raise ValueError("Check DELIVERY_KMH, CONFIRM_TTL and STATUS_SECONDS")
PORT = int(get("PORT", 8000))
HOST = get("RENDER_EXTERNAL_HOSTNAME") or get("PUBLIC_HOST")
CENTRES = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.076, 72.8777),
    "Delhi": (28.6139, 77.209),
    "Hyderabad": (17.385, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}
