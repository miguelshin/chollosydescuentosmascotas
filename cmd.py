# -*- coding: utf-8 -*-
"""Envía una orden al worker de Chrome y espera el resultado.

Uso:
    python cmd.py state
    python cmd.py goto '{"url":"https://..."}'
    python cmd.py click '{"texto":"Comparte"}'
    python cmd.py fill '{"selector":"#titulo","valor":"Hola"}'
    python cmd.py eval '{"script":"document.title"}'
    python cmd.py screenshot '{"ruta":"data/pantalla.png"}'
"""
import json
import sys
import time
from pathlib import Path

BASE = Path(__file__).parent
CMD = BASE / "data" / "cdp_cmd.json"
RES = BASE / "data" / "cdp_result.json"

if len(sys.argv) < 2:
    print(__doc__)
    raise SystemExit

accion = sys.argv[1]
params = {}
if len(sys.argv) > 2:
    raw = sys.argv[2]
    if raw.startswith("@"):
        params = json.loads(Path(raw[1:]).read_text(encoding="utf-8"))
    else:
        params = json.loads(raw)

actual = 0
if CMD.exists():
    try:
        actual = json.loads(CMD.read_text(encoding="utf-8")).get("id", 0)
    except Exception:
        pass
nuevo = actual + 1

CMD.write_text(json.dumps({"id": nuevo, "action": accion, **params},
                          ensure_ascii=False), encoding="utf-8")

for _ in range(240):
    time.sleep(0.5)
    if RES.exists():
        try:
            r = json.loads(RES.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("id") == nuevo:
            print(json.dumps(r, ensure_ascii=False, indent=1))
            raise SystemExit(0 if r.get("ok") else 1)
print("sin respuesta del worker")
raise SystemExit(1)
