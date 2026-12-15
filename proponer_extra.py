# -*- coding: utf-8 -*-
"""
Búsqueda puntual y envío de una propuesta extra (sin esperar al vigilante).

Recorre categorías de precioreal, verifica en la tienda y propone la primera
oferta que pase el control. Actualiza el estado del vigilante para que no
mande otra justo después.
"""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

import ofertas_tech
import proponer
import revisar

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "data" / "vigilancia.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=12)
    ap.add_argument("--paginas", type=int, default=8)
    ap.add_argument("--desde", type=int, default=1)
    ap.add_argument("--max", type=int, default=25)
    args = ap.parse_args()

    token, chat = proponer.cargar_cfg()
    cands = ofertas_tech.descubrir(args.min, args.paginas, args.desde)
    print(f"{len(cands)} candidatos (>= {args.min}%, páginas "
          f"{args.desde}-{args.desde + args.paginas - 1})", flush=True)

    enviadas = 0
    for cand in cands[:args.max]:
        v = ofertas_tech.evaluar(cand)
        if not v:
            continue
        if v.get("error"):
            print(f"  ✗ {cand['nombre'][:45]:<45} {v['error'][:55]}", flush=True)
            continue
        chk = revisar.revisar(v["nombre"], v["url_tienda"], v["tienda_precio"],
                              v["tienda_anterior"], url_precioreal=v["ficha"],
                              categoria="gaming")
        marca = "OK " if chk["ok"] else "-- "
        print(f"  {marca}{v['nombre'][:45]:<45} {chk['texto'].replace(chr(10), ' | ')[:120]}",
              flush=True)
        if not chk["ok"]:
            continue

        oid = hashlib.md5(v["url_tienda"].encode()).hexdigest()[:12]
        d = {
            "id": oid,
            "tienda": v["tienda"],
            "titulo": v["nombre"],
            "url": v["url_tienda"],
            "precio": v["tienda_precio"],
            "precio_anterior": v["tienda_anterior"],
            "categoria": "gaming",
            "envio_gratis": v.get("envio_gratis"),
            "imagen": v.get("imagen"),
            "fecha": datetime.now().isoformat(timespec="seconds"),
        }
        proponer.enviar(d, chk, token, chat)
        print(f"ENVIADA: {v['tienda']} {v['tienda_precio']:.2f} € "
              f"{v['nombre'][:60]}", flush=True)

        # que el vigilante no repita enseguida
        estado = {"propuestas": {}, "ultima": None}
        if ESTADO.exists():
            try:
                estado = json.loads(ESTADO.read_text(encoding="utf-8"))
            except Exception:
                pass
        estado.setdefault("propuestas", {})[oid] = datetime.now().isoformat(
            timespec="seconds")
        estado["ultima"] = datetime.now().isoformat(timespec="seconds")
        ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        enviadas += 1

    print(f"{enviadas} propuestas enviadas", flush=True)


if __name__ == "__main__":
    main()
