# -*- coding: utf-8 -*-
"""
Añade a la bandeja las ofertas de Kiwoko/Tiendanimal con promoción
('-50% en 2ª unidad', packs...), explicando la promoción en vez de descartarla.

Uso: python agregar_iskaypet.py
"""
import json
from pathlib import Path

import finder

PENDING = Path(__file__).parent / "data" / "pending.json"
SEEN = Path(__file__).parent / "data" / "seen.json"

PAGINAS = {
    "tiendanimal": ["https://www.tiendanimal.es/ofertas"],
    "kiwoko": ["https://www.kiwoko.com/promociones", "https://www.kiwoko.com/ofertas"],
}

CATEGORIA = "mascotas"


def main():
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    por_id = {d["id"]: d for d in ofertas}
    anadidas = actualizadas = 0

    for tienda, paginas in PAGINAS.items():
        deals, err = finder.buscar_iskaypet({"nombre": tienda, "paginas": paginas}, "")
        if err:
            print(f"⚠️ {tienda}: {err}")
        for d in deals:
            if not (d.get("descuento") or d.get("promo")):
                continue

            existente = por_id.get(d["id"])
            if existente:
                # actualizar: la promo condicional invalida el % antiguo
                if d.get("promo"):
                    existente["promo"] = d["promo"]
                    existente["descuento"] = None
                    existente["precio_anterior"] = None
                elif d.get("descuento"):
                    existente["descuento"] = d["descuento"]
                    existente["precio_anterior"] = d.get("precio_anterior")
                    existente.pop("promo", None)
                existente["precio"] = d["precio"]
                if d.get("imagen"):
                    existente["imagen"] = d["imagen"]
                actualizadas += 1
                continue

            d["categoria"] = CATEGORIA
            d["canal"] = "nicho"
            ofertas.append(d)
            por_id[d["id"]] = d
            anadidas += 1
            promo = d.get("promo") or f"-{d.get('descuento')}%"
            print(f"  + {tienda:12} {promo:22} {d['precio']:>6.2f} €  {d['titulo'][:45]}")

    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")

    if SEEN.exists():
        seen = set(json.loads(SEEN.read_text(encoding="utf-8")))
        seen |= {d["id"] for d in ofertas}
        SEEN.write_text(json.dumps(sorted(seen)), encoding="utf-8")

    print(f"\nAñadidas {anadidas} · actualizadas {actualizadas}")


if __name__ == "__main__":
    main()
