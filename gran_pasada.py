# -*- coding: utf-8 -*-
"""
Pasada grande manual: recorre todas las categorías de precioreal (varias páginas),
prioriza videojuegos y envía TODAS las ofertas que pasan el control.

Uso: python gran_pasada.py [paginas_por_categoria]
"""
import hashlib
import json
import sys
from datetime import datetime

import ofertas_tech as ot
import proponer
import revisar
import vigilar_ofertas as v

JUEGOS = {
    "videojuegos", "juegos-de-nintendo-switch", "juegos-ps5", "juegos-ps4",
    "juegos-xbox", "mandos", "accesorios-gaming", "accesorios-gaming-para-pc",
    "consolas", "consolas-portatiles", "accesorios-playstation",
    "accesorios-para-nintendo",
}


def recolectar(paginas):
    vistos = {}
    for cat in ot.CATEGORIAS:
        for pag in range(1, paginas + 1):
            url = f"https://www.precioreal.com/comparador/categorias/{cat}"
            if pag > 1:
                url += f"?pagina={pag}"
            try:
                prods = ot.parsear_categoria(url)
            except Exception:
                continue
            for p in prods:
                if not p["precio"] or (p["pct"] or 0) < 15:
                    continue
                if not (ot.PRECIO_MIN <= p["precio"] <= ot.PRECIO_MAX):
                    continue
                if p["en_chollometro"] or p["url"] in vistos:
                    continue
                p["__juego"] = cat in JUEGOS
                vistos[p["url"]] = p
    lista = list(vistos.values())
    lista.sort(key=lambda p: (0 if p["__juego"] else 1, -(p["pct"] or 0)))
    return lista


def main():
    paginas = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    if not v.tomar_bloqueo():
        print("ya hay una pasada en marcha")
        return
    try:
        token, chat = proponer.cargar_cfg()
        estado = v.cargar_estado()
        cands = recolectar(paginas)
        n_juegos = sum(1 for c in cands if c["__juego"])
        print(f"{len(cands)} candidatos ({n_juegos} de videojuegos/consolas)", flush=True)

        enviadas = 0
        for cand in cands:
            try:
                ev = ot.evaluar(cand)
            except Exception as e:
                print(f"  ✗ eval {cand['nombre'][:40]}: {type(e).__name__}", flush=True)
                continue
            if not ev:
                continue
            if ev.get("error"):
                print(f"  ✗ {cand['nombre'][:42]:<42} {ev['error'][:60]}", flush=True)
                continue
            oid = hashlib.md5(ev["url_tienda"].encode()).hexdigest()[:12]
            if any(k.startswith(oid) for k in estado.get("propuestas", {})):
                print(f"  ↺ repetida {cand['nombre'][:40]}", flush=True)
                continue
            try:
                chk = revisar.revisar(ev["nombre"], ev["url_tienda"],
                                      ev["tienda_precio"], ev["tienda_anterior"],
                                      url_precioreal=ev["ficha"], categoria="gaming")
            except Exception as e:
                print(f"  ✗ revisar {cand['nombre'][:40]}: {type(e).__name__}", flush=True)
                continue
            if not chk["ok"]:
                print(f"  -- {cand['nombre'][:42]:<42} "
                      f"{'; '.join(chk['motivos'])[:80]}", flush=True)
                continue
            d = {
                "id": oid,
                "tienda": ev["tienda"],
                "titulo": ev["nombre"],
                "url": ev["url_tienda"],
                "precio": ev["tienda_precio"],
                "precio_anterior": ev["tienda_anterior"],
                "categoria": "gaming",
                "envio_gratis": ev.get("envio_gratis"),
                "imagen": ev.get("imagen"),
                "fecha": datetime.now().isoformat(timespec="seconds"),
            }
            proponer.enviar(d, chk, token, chat)
            estado.setdefault("propuestas", {})[oid] = d["fecha"]
            estado["ultima"] = d["fecha"]
            v.guardar_estado(estado)
            enviadas += 1
            print(f"ENVIADA: {ev['tienda']} {ev['tienda_precio']:.2f} € "
                  f"{ev['nombre'][:60]}", flush=True)
        print(f"total enviadas: {enviadas}", flush=True)
    finally:
        v.soltar_bloqueo()


if __name__ == "__main__":
    main()
