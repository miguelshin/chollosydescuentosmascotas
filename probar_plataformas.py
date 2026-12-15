# -*- coding: utf-8 -*-
"""¿Las ofertas activas que bloquean son de la misma plataforma?"""
import duplicados

for titulo, precio in (("EA SPORTS FC 27 Nintendo Switch 2", 25.99),
                       ("Cyberpunk 2077: Ultimate Edition Nintendo Switch 2", 36.28),
                       ("Black Myth: Wukong", 25.11)):
    print("=" * 70)
    print(titulo)
    r = duplicados.revisar(titulo, precio)
    for o in r["activas"][:5]:
        print(f"  {o['precio']:>7.2f} € {(o['tienda'] or '?'):<12} {(o['estado'] or ''):<20} {o['titulo'][:70]}")
