# -*- coding: utf-8 -*-
"""
Puente para enviar órdenes al worker de Chrome (chollometro_worker.py).

El worker tiene una sola pestaña, así que las órdenes se serializan con un
fichero de bloqueo: si el escáner de ofertas y el botón Publicar coinciden,
uno espera al otro en vez de pisarse la orden.
"""
import json
import os
import time
from pathlib import Path

BASE = Path(__file__).parent
CMD = BASE / "data" / "cdp_cmd.json"
RES = BASE / "data" / "cdp_result.json"
LOCK = BASE / "data" / "cdp_lock"

BLOQUEO_MAX = 180      # segundos antes de considerar el bloqueo abandonado
ESPERA_BLOQUEO = 120   # segundos máximos esperando el turno


def _bloquear(timeout=ESPERA_BLOQUEO):
    inicio = time.time()
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - LOCK.stat().st_mtime > BLOQUEO_MAX:
                    LOCK.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.time() - inicio > timeout:
                return False
            time.sleep(0.25)


def _desbloquear():
    try:
        LOCK.unlink()
    except FileNotFoundError:
        pass


def enviar(accion, espera=300, **params):
    """Envía una orden y espera el resultado. Devuelve dict ok/data/error."""
    if not _bloquear():
        return {"ok": False, "error": "el navegador está ocupado"}
    try:
        actual = 0
        if CMD.exists():
            try:
                actual = json.loads(CMD.read_text(encoding="utf-8")).get("id", 0)
            except Exception:
                pass
        nuevo = actual + 1
        CMD.write_text(json.dumps({"id": nuevo, "action": accion, **params},
                                  ensure_ascii=False), encoding="utf-8")

        for _ in range(int(espera * 2)):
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
    finally:
        _desbloquear()
