# -*- coding: utf-8 -*-
"""
Añade una oferta a mano (para marcas sin rastreo automático, como Dogfy Diet).

Uso:
    python oferta_manual.py --tienda dogfydiet --titulo "Dogfy Diet: 50% en tu primer pedido" ^
        --precio 1 --antes 60 --url "https://www.dogfydiet.com" --descuento 50

La oferta entra en data/pending.json y sale en el blog (python sitio.py).
Si la tienda está en publicacion.solo_web, nunca se publica en Telegram.
"""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

PENDING = Path(__file__).parent / "data" / "pending.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tienda", required=True)
    ap.add_argument("--titulo", required=True)
    ap.add_argument("--precio", type=float, required=True)
    ap.add_argument("--antes", type=float, default=None)
    ap.add_argument("--descuento", type=int, default=None)
    ap.add_argument("--url", required=True)
    ap.add_argument("--imagen", default=None)
    ap.add_argument("--cupon", default=None)
    ap.add_argument("--categoria", default="mascotas")
    args = ap.parse_args()

    ofertas = json.loads(PENDING.read_text(encoding="utf-8")) if PENDING.exists() else []

    deal_id = hashlib.md5(args.url.encode()).hexdigest()[:12]
    if any(d["id"] == deal_id for d in ofertas):
        print("Esa URL ya está en la bandeja.")
        return

    desc = args.descuento
    if desc is None and args.antes and args.antes > args.precio:
        desc = round((1 - args.precio / args.antes) * 100)

    oferta = {
        "id": deal_id,
        "tienda": args.tienda,
        "titulo": args.titulo,
        "url": args.url,
        "precio": args.precio,
        "precio_anterior": args.antes,
        "descuento": desc,
        "categoria": args.categoria,
        "imagen": args.imagen,
        "cupon": args.cupon,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "estado": "aprobada",
        "manual": True,
    }
    ofertas.append(oferta)
    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ Añadida: {args.titulo[:60]}")
    print("   Ahora: python sitio.py  (y se sube con subir_github.py)")


if __name__ == "__main__":
    main()
