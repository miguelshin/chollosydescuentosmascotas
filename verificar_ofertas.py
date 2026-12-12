# -*- coding: utf-8 -*-
"""
Verifica que las ofertas guardadas siguen siendo válidas (precio actual).

- Si el precio ha subido o ya no hay descuento, la marca como "caducada"
- Si ha bajado, actualiza el precio (mejor chollo)

Uso:
    python verificar_ofertas.py            # 15 ofertas de mascotas
    python verificar_ofertas.py --n 40
"""
import argparse
import json
from pathlib import Path

import finder

PENDING = Path(__file__).parent / "data" / "pending.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    args = ap.parse_args()

    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("publicada")
            and d.get("estado") != "descartada"]
    cand.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))

    ok = subida = bajada = sin_datos = 0
    for d in cand[:args.n]:
        precio, _ = finder.precio_actual(d["url"])
        nombre = d["titulo"][:48]
        if not precio:
            sin_datos += 1
            print(f"  ?  {nombre} (no se pudo leer el precio)")
            continue
        guardado = d["precio"]
        if precio > guardado * 1.02:
            # ha subido más de un 2%
            d["estado"] = "caducada"
            print(f"  ✗  {nombre}: {guardado:.2f} -> {precio:.2f} (SUBIÓ, descartada)")
            subida += 1
        elif precio < guardado * 0.98:
            d["precio"] = precio
            if d.get("precio_anterior"):
                d["descuento"] = round((1 - precio / d["precio_anterior"]) * 100)
            print(f"  ↓  {nombre}: {guardado:.2f} -> {precio:.2f} (MEJOR)")
            bajada += 1
        else:
            print(f"  ✓  {nombre}: {precio:.2f} € (igual)")
            ok += 1

    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"\nVigentes: {ok} · mejoradas: {bajada} · descartadas: {subida} "
          f"· sin datos: {sin_datos}")


if __name__ == "__main__":
    main()
