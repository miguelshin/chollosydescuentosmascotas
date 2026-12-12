# -*- coding: utf-8 -*-
"""
Revisión manual de ofertas: aprobar o descartar.

Uso:
    python aprobar.py            # revisa las pendientes
    python aprobar.py --listar   # solo muestra, sin interactuar
"""
import argparse
import json
from pathlib import Path

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"


def cargar():
    if not PENDING.exists():
        print("No hay bandeja: ejecuta antes 'python finder.py'.")
        raise SystemExit
    return json.loads(PENDING.read_text(encoding="utf-8"))


def guardar(ofertas):
    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")


def mostrar(ofertas, solo_pendientes=True):
    lista = [o for o in ofertas if o.get("estado") == "pendiente"] if solo_pendientes else ofertas
    lista.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))
    print(f"\n{'#':>3} {'dto':>4} {'precio':>8}  {'tienda':<13} título")
    print("-" * 100)
    for i, d in enumerate(lista, 1):
        ant = f"({d['precio_anterior']:.2f})" if d.get("precio_anterior") else ""
        print(f"{i:>3} {str(d.get('descuento') or '-') + '%':>4} "
              f"{d['precio']:>7.2f}€ {ant:<9} {d['tienda']:<13} {d['titulo'][:52]}")
    return lista


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listar", action="store_true")
    args = ap.parse_args()

    ofertas = cargar()
    lista = mostrar(ofertas)

    if not lista:
        print("\nNo quedan ofertas pendientes de revisar.")
        return
    if args.listar:
        return

    print("\nComandos:  a <n>  aprobar | d <n>  descartar | aa  aprobar todas | "
          "dd  descartar todas | q  salir")
    while True:
        cmd = input("> ").strip().lower()
        if cmd in ("q", ""):
            break
        partes = cmd.split()
        accion = partes[0]
        try:
            if accion in ("a", "d") and len(partes) == 2:
                idx = int(partes[1]) - 1
                if not 0 <= idx < len(lista):
                    print("número fuera de rango")
                    continue
                d = lista[idx]
                d["estado"] = "aprobada" if accion == "a" else "descartada"
                print(f"{'✅ aprobada' if accion == 'a' else '🗑 descartada'}: "
                      f"{d['titulo'][:60]}")
            elif accion in ("aa", "dd"):
                nuevo = "aprobada" if accion == "aa" else "descartada"
                for d in lista:
                    if d.get("estado") == "pendiente":
                        d["estado"] = nuevo
                print(f"todas -> {nuevo}")
            else:
                print("comando no reconocido")
        except ValueError:
            print("usa: a 3 / d 3")

    guardar(ofertas)
    ap = sum(1 for d in ofertas if d.get("estado") == "aprobada")
    print(f"\nGuardado. Aprobadas totales: {ap}. Siguiente paso: "
          f"python publicar.py --canal")


if __name__ == "__main__":
    main()
