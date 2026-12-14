# -*- coding: utf-8 -*-
"""
Planificador del vigilante de ofertas.

Lanza `vigilar_ofertas.py --una` cada 20 minutos entre las 07:00 y las 23:00.
Se comprueba cada 30 segundos (no un sleep largo), así se recupera solo si el
PC se suspende, se bloquea o una pasada se cuelga (se corta a los 10 min).
"""
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
PY = sys.executable
SCRIPT = BASE / "vigilar_ofertas.py"
LOG = BASE / "data" / "vigilancia.log"

INTERVALO = 20 * 60
LIMITE = 10 * 60
HORA_INICIO = 7
HORA_FIN = 23


def log(msg):
    linea = f"{datetime.now():%Y-%m-%d %H:%M:%S} planificador: {msg}"
    print(linea, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def main():
    log("iniciado (cada 20 min, 07:00-23:00)")
    ultima = None
    while True:
        ahora = datetime.now()
        en_horas = HORA_INICIO <= ahora.hour < HORA_FIN
        toca = ultima is None or (ahora - ultima).total_seconds() >= INTERVALO
        if en_horas and toca:
            log("lanzo pasada")
            try:
                subprocess.run([PY, str(SCRIPT), "--una"], cwd=str(BASE),
                               timeout=LIMITE)
            except subprocess.TimeoutExpired:
                log("pasada cortada por tiempo")
            except Exception as e:
                log(f"error al lanzar: {type(e).__name__}: {e}")
            ultima = datetime.now()
        time.sleep(30)


if __name__ == "__main__":
    main()
