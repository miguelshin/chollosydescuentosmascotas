# -*- coding: utf-8 -*-
"""
Precios de hotel en Skyscanner para combinarlos con los vuelos.

Descarga la página de hoteles de la ciudad con las fechas de la escapada y lee
el precio mínimo por noche ("Hoteles 3 estrellas ... a partir de X € por noche").
El total vuelo + hotel es una estimación (vuelo y hotel se reservan por separado,
no es un paquete cerrado de Skyscanner).
"""
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

BASE = Path(__file__).resolve().parent
CIUDADES = BASE / "data" / "hoteles_ciudades.json"
CABECERAS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
    "Accept-Language": "es-ES,es;q=0.9",
}
ALIAS = {
    "PMI": "palma-de-mallorca", "MXP": "milan", "FCO": "roma", "VCE": "venecia",
    "LIS": "lisboa", "OPO": "oporto", "BCN": "barcelona", "STN": "londres",
    "LHR": "londres", "ORY": "paris", "CDG": "paris", "AMS": "amsterdam",
    "PRG": "praga", "BUD": "budapest", "VIE": "viena", "CPH": "copenhague",
    "ATH": "atenas", "IST": "estambul", "RAK": "marrakech", "RBA": "rabat",
    "LPA": "las-palmas-de-gran-canaria", "ACE": "lanzarote", "KRK": "cracovia",
    "GDN": "gdansk", "DUB": "dublin", "BRU": "bruselas", "TFS": "tenerife",
}


def _norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _mapa():
    if CIUDADES.exists():
        try:
            return json.loads(CIUDADES.read_text(encoding="utf-8"))
        except Exception:
            pass
    mapa = {}
    try:
        r = requests.get("https://www.skyscanner.es/hoteles", headers=CABECERAS, timeout=30)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.find_all("a", href=True):
                hr = a["href"]
                m = re.search(r"/hoteles/[^/]+/([a-z0-9-]+)-hoteles/ci-\d+", hr)
                if m and "/cerca-de-" not in hr:
                    mapa.setdefault(m.group(1), hr.split("?")[0])
            if mapa:
                base = r.url.split("/hoteles")[0]
                mapa = {k: (v if v.startswith("http") else base + v) for k, v in mapa.items()}
                CIUDADES.parent.mkdir(parents=True, exist_ok=True)
                CIUDADES.write_text(json.dumps(mapa, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass
    return mapa


def url_ciudad(nombre="", codigo=""):
    mapa = _mapa()
    if not mapa:
        return None
    cand = []
    if codigo and str(codigo).upper() in ALIAS:
        cand.append(ALIAS[str(codigo).upper()])
    if nombre:
        cand.append(_norm(nombre))
    for c in cand:
        if c in mapa:
            return mapa[c]
    # coincidencia parcial (p. ej. "Rabat Sale" -> "rabat")
    for c in cand:
        for k, v in mapa.items():
            if c.startswith(k) or k.startswith(c):
                return v
    return None


def precio(nombre="", codigo="", checkin="", checkout=""):
    """Devuelve {'noche': €, 'noches': n, 'total': €} o None."""
    url = url_ciudad(nombre, codigo)
    if not url or not checkin or not checkout:
        return None
    try:
        from datetime import date
        d1, d2 = date.fromisoformat(checkin), date.fromisoformat(checkout)
        noches = max(1, (d2 - d1).days)
        r = requests.get(url, headers=CABECERAS, timeout=30,
                         params={"checkin": checkin, "checkout": checkout,
                                 "adults": 1, "rooms": 1})
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        txt = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
        vals = []
        for m in re.finditer(r"a partir de\s*([\d.]+(?:,\d{2})?|\d+)\s*€\s*por noche", txt):
            try:
                vals.append(float(m.group(1).replace(".", "").replace(",", ".")))
            except ValueError:
                pass
        if not vals:
            return None
        noche = min(vals)
        return {"noche": noche, "noches": noches, "total": round(noche * noches, 2)}
    except Exception:
        return None
