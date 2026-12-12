# -*- coding: utf-8 -*-
"""Puente para enviar órdenes al worker de Chrome (chollometro_worker.py)."""
import json
import time
from pathlib import Path

BASE = Path(__file__).parent
CMD = BASE / "data" / "cdp_cmd.json"
RES = BASE / "data" / "cdp_result.json"


def enviar(accion, **params):
    """Envía una orden y espera el resultado. Devuelve dict ok/data/error."""
    actual = 0
    if CMD.exists():
        try:
            actual = json.loads(CMD.read_text(encoding="utf-8")).get("id", 0)
        except Exception:
            pass
    nuevo = actual + 1
    CMD.write_text(json.dumps({"id": nuevo, "action": accion, **params},
                              ensure_ascii=False), encoding="utf-8")

    for _ in range(600):           # hasta 5 minutos
        time.sleep(0.5)
        if not RES.exists():
            continue
        try:
            r = json.loads(RES.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("id") == nuevo:
            return r
    return {"ok": False, "error": "sin respuesta del worker"}
