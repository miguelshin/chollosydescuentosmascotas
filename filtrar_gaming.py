# -*- coding: utf-8 -*-
"""Filtra candidatos de gaming: precio real (precioreal) + duplicado (Chollometro)."""
import precioreal
import puente

CANDIDATOS = [
    ("Rayman Legends Retold", 30.50),
    ("Just Dance Decades of Hits", 26.99),
    ("Assassin's Creed Shadows Switch 2", 26.99),
    ("Toy Story Retro Roundup", 36.90),
    ("Mario Kart World", 73.99),
    ("Super Mario Party Jamboree", 67.90),
    ("Donkey Kong Bananza", 56.12),
]

for nombre, precio in CANDIDATOS:
    print("=" * 70)
    print(f"{nombre} — {precio:.2f} €")
    try:
        res = precioreal.buscar(nombre, limite=3)
    except Exception as e:
        print("  precioreal:", type(e).__name__, e)
        continue
    if not res:
        print("  sin resultados en precioreal")
        continue
    p = res[0]
    print(f"  ficha: {p['nombre'][:55]} | {p['precio']} €")
    try:
        v = precioreal.veredicto(p["url"], precio)
        print("  " + precioreal.formatear(v).replace("\n", "\n  "))
    except Exception as e:
        print("  veredicto:", type(e).__name__, e)
    r = puente.enviar("comparar_chollo", q=nombre, precio=precio, espera=45)
    if r.get("ok"):
        d = r.get("data") or {}
        print(f"  chollometro: existe={d.get('existe')} precio={d.get('precio')} "
              f"fecha={d.get('fecha')} mas_barato={d.get('mas_barato')}")
    else:
        print("  chollometro:", r.get("error"))
