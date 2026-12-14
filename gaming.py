# -*- coding: utf-8 -*-
"""
Busca ofertas de gaming (PS5 / Switch / Switch 2) en varias tiendas,
compara precios entre ellas y envía las mejores a Telegram con botones.
"""
import hashlib
import json
import re
import unicodedata
from datetime import datetime
from html import unescape
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup

import finder

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"

CONSULTAS = ["juego switch 2", "mando ps5", "cargador ps5", "funda switch 2"]
MIN_DTO = 15


def norm(t):
    s = unicodedata.normalize("NFD", (t or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s)


def clave(t):
    palabras = [w for w in norm(t).split()
                if len(w) > 2 and w not in
                ("para", "the", "and", "con", "del", "los", "las", "nintendo",
                 "switch", "playstation", "ps5", "juego", "edicion")]
    return " ".join(palabras[:4])


def to_float(x):
    return finder.to_float(x)


def buscar_game(q):
    url = f"https://www.game.es/buscar/{requests.utils.quote(q)}"
    r = finder.fetch(url, timeout=25)
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for c in soup.select("article"):
        img = c.select_one("img[alt]")
        a = c.select_one("a[href]")
        texto = c.get_text(" ", strip=True)
        importes = re.findall(r"\d+[.,]\d{2}\s*€", texto)
        if not (img and a and importes):
            continue
        precio = to_float(importes[-1])
        if not precio:
            continue
        out.append({"tienda": "game", "titulo": img.get("alt"),
                    "url": "https://www.game.es" + a["href"],
                    "precio": precio, "texto": texto,
                    "imagen": None})
    return out


def buscar_miravia(q):
    url = f"https://www.miravia.es/search?q={requests.utils.quote(q)}"
    r = finder.fetch(url, timeout=25)
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for b in soup.find_all("script", type="application/ld+json"):
        try:
            d = json.loads(b.string or "")
        except Exception:
            continue
        if not isinstance(d, dict) or d.get("@type") != "ItemList":
            continue
        for li in d.get("itemListElement", [])[:30]:
            it = li.get("item", li)
            nombre = it.get("name")
            of = it.get("offers") or {}
            precio = to_float(of.get("price") or of.get("lowPrice"))
            link = it.get("url")
            if nombre and precio and link:
                out.append({"tienda": "miravia", "titulo": nombre,
                            "url": link if link.startswith("http") else "https:" + link,
                            "precio": precio, "texto": "", "imagen": None})
    return out


def buscar_pcc(q):
    deals, _ = finder.buscar_pccomponentes(
        {"busqueda": "https://www.pccomponentes.com/buscar/?query={q}"}, q)
    return [{"tienda": "pccomponentes", "titulo": d["titulo"], "url": d["url"],
             "precio": d["precio"], "texto": "", "imagen": d.get("imagen")}
            for d in deals if d.get("precio")]


def main():
    todos = []
    for q in CONSULTAS:
        for fn in (buscar_game, buscar_miravia, buscar_pcc):
            try:
                todos.extend(fn(q))
            except Exception as e:
                print(f"{fn.__name__}/{q}: {type(e).__name__}")

    # agrupar por producto y quedarse con el más barato
    grupos = {}
    for d in todos:
        grupos.setdefault(clave(d["titulo"]), []).append(d)

    mejores = []
    for k, lista in grupos.items():
        lista.sort(key=lambda x: x["precio"])
        mejor = lista[0]
        mejor["otras"] = [x for x in lista[1:] if x["precio"] > mejor["precio"]]
        mejores.append(mejor)

    mejores.sort(key=lambda x: x["precio"])
    for d in mejores[:15]:
        otras = d["otras"]
        if not otras:
            continue
        ahorro = otras[0]["precio"] - d["precio"]
        pct = round(ahorro / otras[0]["precio"] * 100)
        comparativa = " · ".join(f"{o['tienda']} {o['precio']:.2f}€"
                                 for o in otras[:3])
        print(f"{d['tienda']:<13} {d['precio']:>7.2f} € (-{pct}% vs {otras[0]['tienda']})"
              f" | {d['titulo'][:55]}")
        print(f"   otras: {comparativa}")
        print(f"   {d['url'][:95]}")


if __name__ == "__main__":
    main()
