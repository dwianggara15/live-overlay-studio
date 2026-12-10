import os
import socket
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH = DATA_DIR / "studio_server.log"

# Single-instance check: exit quietly if port 3500 is already bound
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
    probe.settimeout(0.4)
    if probe.connect_ex(("127.0.0.1", 3500)) == 0:
        sys.exit(0)

os.chdir(str(BASE_DIR))

# pythonw.exe has stdout/stderr = None; redirect both before uvicorn touches isatty()
log_file = open(LOG_PATH, "w", encoding="utf-8", buffering=1)
sys.stdout = log_file
sys.stderr = log_file

import uvicorn  # noqa: E402
from app.main import fast_app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(
        fast_app,
        host="127.0.0.1",
        port=3500,
        workers=1,
        use_colors=False,
        log_level="info",
    )
