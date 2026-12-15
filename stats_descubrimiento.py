# -*- coding: utf-8 -*-
"""Por qué salen pocas ofertas: recuento en el descubrimiento de precioreal."""
import ofertas_tech as ot

tot = pct_ok = en_chollo = fuera_precio = cands = 0
perdidas_por_chollo = 0
ejemplos_chollo = []

for cat in ot.CATEGORIAS:
    for pag in (1, 2):
        url = f"https://www.precioreal.com/comparador/categorias/{cat}"
        if pag > 1:
            url += f"?pagina={pag}"
        try:
            prods = ot.parsear_categoria(url)
        except Exception:
            continue
        for p in prods:
            tot += 1
            if (p["pct"] or 0) < ot.MIN_PCT:
                continue
            pct_ok += 1
            if p["en_chollometro"]:
                en_chollo += 1
                if (p["pct"] or 0) >= 25 and len(ejemplos_chollo) < 12:
                    ejemplos_chollo.append(f"-{p['pct']}% {p['precio']:>7.2f} € {p['nombre'][:55]}")
                continue
            if not (ot.PRECIO_MIN <= (p["precio"] or 0) <= ot.PRECIO_MAX):
                fuera_precio += 1
                continue
            cands += 1

print(f"productos vistos: {tot}")
print(f"con >= {ot.MIN_PCT}% de bajada: {pct_ok}")
print(f"  de esos, marcados 'En Chollometro': {en_chollo}")
print(f"  fuera de rango de precio: {fuera_precio}")
print(f"  candidatos finales: {cands}")
print("\nejemplos descartados solo por estar ya en Chollometro:")
for e in ejemplos_chollo:
    print("  ", e)
