"""HTTP entrypoint for the container and local all-in-one build."""

import uvicorn
from backend.app.config import PORT, PROD
from scripts.seed import seed

if __name__ == "__main__":
    seed()
    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0" if PROD else "127.0.0.1",
        port=PORT,
        workers=1,
        access_log=False,
    )
