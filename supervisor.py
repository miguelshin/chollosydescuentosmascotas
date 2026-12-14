# -*- coding: utf-8 -*-
"""Supervisor: mantiene vivo chollometro_worker.py (lo reinicia si muere)."""
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).parent
SCRIPT = BASE / "chollometro_worker.py"
LOG = BASE / "data" / "supervisor.log"

while True:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')} arrancando worker\n")
        p = subprocess.Popen([sys.executable, str(SCRIPT)], cwd=str(BASE),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p.wait()
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')} worker salió con {p.returncode}\n")
    except Exception as e:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"error: {e}\n")
    time.sleep(5)
