# -*- coding: utf-8 -*-
"""Supervisor del escucha de botones: lo relanza si se cae."""
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).parent
SCRIPT = BASE / "bot_listener.py"
LOG = BASE / "data" / "supervisor.log"


def _log(txt):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {txt}\n")
    except Exception:
        pass


while True:
    try:
        _log("arrancando listener")
        p = subprocess.Popen([sys.executable, str(SCRIPT)], cwd=str(BASE),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p.wait()
        _log(f"listener salió con {p.returncode}")
    except Exception as e:
        _log(f"error supervisor_bot: {e}")
    time.sleep(5)
