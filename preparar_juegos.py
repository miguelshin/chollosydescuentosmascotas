# -*- coding: utf-8 -*-
"""Prepara varios videojuegos con descuento para el flujo automático."""
import json
from pathlib import Path

import finder

BUSQUEDAS = ["cyberpunk 2077", "hogwarts legacy", "the last of us part i",
             "gran turismo 7", "god of war ragnarok"]

DESCRIPCIONES = {
    "cyberpunk": (
        "Cyberpunk 2077 en su edición Ultimate: incluye el juego base y la expansión "
        "Phantom Liberty, más de 100 horas si te lo tomas con calma.\n"
        "• Por qué es buena oferta: 33,90 € frente a 61,99 €, un 45% menos. La "
        "edición completa suele quedarse cerca de 50 €.\n"
        "• Puntos fuertes: mundo abierto enorme, historia muy cuidada y mejor "
        "rendimiento tras las actualizaciones.\n"
        "• Si te gustan los RPG con decisiones y estética futurista, es de los "
        "imprescindibles de la generación."),
    "hogwarts": (
        "Hogwarts Legacy para Xbox Series X, el juego ambientado en el mundo de Harry "
        "Potter un siglo antes de los libros.\n"
        "• Por qué es buena oferta: 13,99 € frente a 29,99 €, un 53% menos, de los "
        "precios más bajos que se ven en formato físico.\n"
        "• Puntos fuertes: castillo de Hogwarts recreado con mucho detalle, clases de "
        "magia y exploración a tu ritmo.\n"
        "• Ideal si te gusta el universo y quieres un juego largo para estas fechas."),
    "last of us": (
        "The Last of Us Part I para PS5, el remake completo del primer juego.\n"
        "• Por qué es buena oferta: 47,57 € frente a 79,98 €, un 41% menos; es de los "
        "precios más bajos del remake en físico.\n"
        "• Puntos fuertes: apartado técnico excelente, historia que engancha y "
        "controles adaptados al mando de PS5.\n"
        "• Una buena forma de jugarlo si no lo hiciste en PS3 o PS4."),
    "gran turismo": (
        "Gran Turismo 7 para PS5, el simulador de conducción de Polyphony Digital.\n"
        "• Por qué es buena oferta: 46,74 € frente a 79,98 €, un 42% menos.\n"
        "• Puntos fuertes: más de 400 coches, circuitos clásicos y modo carrera "
        "completo; funciona muy bien con mando.\n"
        "• Si te gusta la conducción, es el referente de la consola."),
    "god of war": (
        "God of War Ragnarök para PS5, la continuación de la saga nórdica de Kratos.\n"
        "• Por qué es buena oferta: 54,73 € frente a 79,98 €, un 32% menos.\n"
        "• Puntos fuertes: campaña larga, combates muy cuidados y doblaje al "
        "castellano.\n"
        "• De los exclusivos de PlayStation mejor valorados."),
}


def clave_para(titulo):
    t = titulo.lower()
    for k in DESCRIPCIONES:
        if k in t:
            return k
    return None


candidatos = []
for q in BUSQUEDAS:
    deals, err = finder.buscar_pccomponentes(
        {"busqueda": "https://www.pccomponentes.com/buscar/?query={q}"}, q)
    if err:
        print(f"{q}: {err}")
    for d in deals:
        if not d.get("precio_anterior"):
            continue
        desc_pct = d.get("descuento") or 0
        if not (20 <= desc_pct <= 60):
            continue
        clave = clave_para(d["titulo"])
        if not clave:
            continue
        if any(c["url"] == d["url"] for c in candidatos):
            continue
        candidatos.append({
            "url": d["url"],
            "titulo": f"{d['titulo'][:95]} por {d['precio']:.2f} €".replace(".", ","),
            "actual": f"{d['precio']:.2f}".replace(".", ","),
            "habitual": f"{d['precio_anterior']:.2f}".replace(".", ","),
            "descripcion": DESCRIPCIONES[clave],
        })
        print(f"+ {desc_pct}% {d['precio']} | {d['titulo'][:60]}")

Path("data/params_juegos.json").write_text(
    json.dumps({"candidatos": candidatos}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\n{len(candidatos)} candidatos guardados")
