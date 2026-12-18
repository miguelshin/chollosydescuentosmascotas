# -*- coding: utf-8 -*-
"""
Vuelos baratos detectados en Skyscanner (escapadas desde Madrid y Málaga).

Lee las páginas públicas de ofertas "vuelos desde" de Skyscanner (se actualizan
varias veces al día) y envía a Miguel por Telegram los chollos nuevos:
  - fin de semana / escapada corta: 2-4 días
  - una semana: 5-9 días
  - 10-16 días (destinos más lejanos)
El estado de lo ya avisado se guarda en data/vuelos_estado.json para no repetir.

Uso:
    python vuelos.py            # consulta y avisa de lo nuevo
    python vuelos.py --seco     # solo muestra lo encontrado, sin enviar
"""
import argparse
import json
import re
import time
from datetime import date, datetime
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup

import sky
import paquetes

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "data" / "vuelos_estado.json"
LOG = BASE / "data" / "vuelos.log"

FUENTES = {
    "Madrid (MAD)": "https://www.skyscanner.es/vuelos-desde/mad/vuelos-baratos-de-madrid-barajas-aeropuerto.html",
    "Málaga (AGP)": "https://www.skyscanner.es/vuelos-desde/agp/vuelos-baratos-de-malaga-aeropuerto.html",
    "Barcelona (BCN)": "https://www.skyscanner.es/vuelos-desde/bcn/vuelos-baratos-de-barcelona-aeropuerto.html",
}
# Palma (PMI) se mira aparte: solo verano (junio-septiembre) y siempre IDA Y VUELTA
PALMA = {"Madrid (MAD)": "MAD", "Málaga (AGP)": "AGP", "Barcelona (BCN)": "BCN"}
MESES_PALMA = {6, 7, 8, 9}
PALMA_PRECIO_MAX = 150.0
CAT_VERANO = ("verano", "Palma en verano (ida y vuelta, jun-sep)")
# Reglas de avisos:
#   - paquete vuelo+hotel "económico": hasta 90 €/día por persona (160 €/día en destinos exóticos)
#   - aviso de solo vuelo en destinos normales: únicamente si el ida y vuelta baja de 100 €
#   - destinos exóticos/largo radio (Corea, Bangkok, Japón, Maldivas, Filipinas,
#     Polinesia Francesa, Argentina...): se permiten vuelos baratos sin hotel
#     (hasta VUELO_EXOTICO_MAX) y también paquetes con hotel barato
VUELO_SOLO_MAX = 100.0
VUELO_EXOTICO_MAX = 1200.0
PAQUETE_MAX_DIA = 90.0
PAQUETE_MAX_DIA_EXOTICO = 160.0
EXOTICOS = {
    # Corea del Sur
    "ICN", "GMP", "PUS",
    # Tailandia (Bangkok y otras)
    "BKK", "DMK", "HKT", "CNX",
    # Japón
    "NRT", "HND", "KIX", "ITM", "NGO", "FUK", "CTS", "OKA",
    # Maldivas
    "MLE",
    # Islas Filipinas
    "MNL", "CEB", "DVO", "ILO", "KLO",
    # Polinesia Francesa
    "PPT", "BOB", "RFP", "MOZ", "HUH",
    # Argentina
    "EZE", "AEP", "COR", "MDZ", "IGR", "BRC", "ROS", "SLA", "NQN", "USH",
    # Otros destinos exóticos / largo radio
    "DPS", "SGN", "HAN", "KUL", "SIN", "PEK", "PVG", "HKG", "TPE",
    "DEL", "BOM", "CMB", "KTM", "CUN", "PUJ", "MEX", "HAV", "BOG",
    "LIM", "SCL", "GRU", "GIG", "EZE", "MRU", "SEZ", "ZNZ", "CPT",
    "JNB", "NBO", "SYD", "MEL", "AKL", "NAN", "PPT",
}
CABECERAS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
    "Accept-Language": "es-ES,es;q=0.9",
}
# (clave, nombre, días mínimos, días máximos, precio máximo €)
CATEGORIAS = [
    ("finde", "Finde / escapada corta (2-4 días)", 2, 4, 80),
    ("semana", "Una semana (5-9 días)", 5, 9, 110),
    ("larga", "10-16 días", 10, 16, 500),
]
MAX_POR_CATEGORIA = 1     # la mejor oferta por categoría y origen en cada pasada
MESES_CORTOS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
                "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}


def log(msg):
    linea = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(linea, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def _precio(txt):
    m = re.search(r"([\d.]+,\d{2}|\d+)\s*€", txt or "")
    if not m:
        return None
    try:
        return float(m.group(1).replace(".", "").replace(",", "."))
    except ValueError:
        return None


def parsear(html, origen_pagina):
    """Saca los chollos de vuelos de una página 'vuelos desde'."""
    soup = BeautifulSoup(html or "", "html.parser")
    out = {}
    hoy = date.today()
    for a in soup.find_all("a", href=True):
        href = a.get("href") or ""
        m = re.search(r"/transport/flights/([A-Z]{3})/([A-Z]{3})/(\d{8})/(\d{8})", href)
        if not m:
            continue
        texto = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if "por pasajero" not in texto.lower() or "€" not in texto:
            continue
        precio = _precio(texto)
        if not precio:
            continue
        ciudad = texto.split(". ", 1)[0].strip()
        if not ciudad or len(ciudad) > 45 or "€" in ciudad:
            continue
        try:
            salida = datetime.strptime(m.group(3), "%Y%m%d").date()
            vuelta = datetime.strptime(m.group(4), "%Y%m%d").date()
        except ValueError:
            continue
        dias = (vuelta - salida).days
        if salida < date.fromordinal(hoy.toordinal() + 2):
            continue
        if dias < 2 or dias > 16:
            continue
        # Palma: solo interesa en verano (junio-septiembre)
        if m.group(2).upper() == "PMI" and salida.month not in MESES_PALMA:
            continue
        clave = f"{m.group(1)}|{m.group(2)}|{m.group(3)}|{m.group(4)}"
        if clave in out:
            continue
        directo = "directo" in texto.lower()
        aerolinea = None
        ma = re.search(r"con ([A-Za-zÁÉÍÓÚáéíóúñÑ0-9 .&'-]+?)(?:\.|$)", texto)
        if ma:
            aerolinea = ma.group(1).strip()[:30]
        out[clave] = {
            "clave": clave,
            "origen": m.group(1),
            "destino": m.group(2),
            "ciudad": ciudad,
            "precio": precio,
            "salida": salida.isoformat(),
            "vuelta": vuelta.isoformat(),
            "dias": dias,
            "directo": directo,
            "aerolinea": aerolinea,
            "url": ("https://www.skyscanner.es" + href.split("?")[0]
                    + "?locale=es-ES&market=ES&currency=EUR"),
        }
    return out


def deals_palma_verano(cliente, origen_code):
    """Ida y vuelta a Palma en verano (jun-sep), buscando ida/vuelta reales:
    en cada mes un viernes→lunes (4 días) y un sábado→sábado (7 días)."""
    out = {}
    for mes in sorted(MESES_PALMA):
        for d1, d2 in sky.rango_finde(mes, 2027):
            try:
                res = sky.mejor(cliente, origen_code, "PMI", d1, d2)
            except Exception:
                res = None
            if not res:
                continue
            o = res["mejor"]
            clave = f"API|{origen_code}|PMI|{d1:%Y%m%d}|{d2:%Y%m%d}"
            out[clave] = {
                "clave": clave,
                "origen": origen_code,
                "destino": "PMI",
                "ciudad": "Palma de Mallorca",
                "precio": o["precio"],
                "salida": d1.isoformat(),
                "vuelta": d2.isoformat(),
                "dias": (d2 - d1).days,
                "directo": o["directo"],
                "aerolinea": o["aerolinea"],
                "url": o["url"],
            }
    return out


def categoria_de(o):
    if o.get("destino") == "PMI":
        mes = datetime.fromisoformat(o["salida"]).month
        if mes in MESES_PALMA and o["precio"] <= PALMA_PRECIO_MAX:
            return CAT_VERANO
        return None, None
    if o.get("solo_ida") or not o.get("vuelta"):
        return None, None
    for clave, nombre, dmin, dmax, pmax in CATEGORIAS:
        if dmin <= o["dias"] <= dmax and o["precio"] <= pmax:
            return clave, nombre
    return None, None


def _fecha_corta(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.day} {list(MESES_CORTOS)[d.month - 1]}"


def url_paquete(o):
    """Enlace de Skyscanner Paquetes (vuelo + hotel juntos) para esas fechas."""
    return (f"https://www.skyscanner.es/paquetes-vacaciones/"
            f"{o['origen']}/{o['destino']}/{o['salida']}/{o['vuelta']}"
            f"?adultsv2=1&sort=CHEAPEST")


def _orden_categorias():
    return [(CAT_VERANO[0], CAT_VERANO[1])] + [
        (c[0], c[1]) for c in CATEGORIAS]


def mensaje(origen_nombre, lista):
    lineas = [f"✈️ Vuelos baratos desde {origen_nombre} (Skyscanner)", ""]
    for cat_clave, cat_nombre in _orden_categorias():
        grupo = [o for o in lista if o.get("_cat") == cat_clave]
        if not grupo:
            continue
        lineas.append(f"{cat_nombre}:")
        for o in grupo:
            extra = [f"{_fecha_corta(o['salida'])} → {_fecha_corta(o['vuelta'])}",
                     f"{o['dias']} días"]
            if o.get("directo"):
                extra.append("directo")
            if o.get("aerolinea"):
                extra.append(o["aerolinea"])
            lineas.append(f"• {o['ciudad']} ({o['destino']}): vuelo solo "
                          f"{o['precio']:.0f} € · " + " · ".join(extra))
            pq = o.get("paquete")
            if pq:
                est = f"{pq['estrellas']}★ " if pq.get("estrellas") else ""
                sc = f" ({pq['score']}/5)" if pq.get("score") else ""
                comida = pq.get("comida") or ""
                agente = pq.get("agente") or ""
                lineas.append(f"  🏨 {pq['hotel']} {est}{sc} · vuelo+hotel "
                              f"{pq['precio']:.0f} €"
                              + (f" · {agente}" if agente else "")
                              + (f" · {comida}" if comida else ""))
            lineas.append("  🔗 Vuelo + hotel: " + url_paquete(o))
        lineas.append("")
    return "\n".join(lineas).strip()


def cargar_estado():
    if ESTADO.exists():
        try:
            return json.loads(ESTADO.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"vistos": {}, "ultimo": None}


def guardar_estado(e):
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def enviar(token, chat, texto):
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": texto[:4090],
                                "disable_web_page_preview": True}, timeout=30)
        if r.status_code == 200:
            return True
        log(f"telegram {r.status_code}: {r.text[:120]}")
    except Exception as ex:
        log(f"telegram error: {type(ex).__name__}")
    return False


def una_pasada(seco=False):
    estado = cargar_estado()
    ahora = datetime.now()
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = cfg["telegram"]
    token, chat = tg["bot_token"].strip(), str(tg["chat_id"]).strip()

    por_origen = {}
    total = 0
    fuentes_ok = 0
    for origen_nombre, url in FUENTES.items():
        try:
            r = requests.get(url, headers=CABECERAS, timeout=30)
            if r.status_code != 200:
                log(f"{origen_nombre}: HTTP {r.status_code}")
                continue
            deals = parsear(r.text, origen_nombre)
        except Exception as e:
            log(f"{origen_nombre}: error {type(e).__name__}")
            continue
        por_origen[origen_nombre] = deals
        total += len(deals)
        fuentes_ok += 1
        log(f"{origen_nombre}: {len(deals)} ofertas en la página")

    if fuentes_ok == 0:
        log("sin conexión con Skyscanner: no se marca como consultado, se reintentará")
        return

    # Palma en verano: ida y vuelta real con la API de búsqueda de Skyscanner
    try:
        cliente = sky.Cliente()
    except Exception as e:
        cliente = None
        log(f"sky cliente: error {type(e).__name__}")
    if cliente:
        for origen_nombre, codigo in PALMA.items():
            try:
                deals = deals_palma_verano(cliente, codigo)
            except Exception as e:
                log(f"Palma verano {origen_nombre}: error {type(e).__name__}")
                continue
            por_origen.setdefault(origen_nombre, {}).update(deals)
            total += len(deals)
            log(f"Palma verano {origen_nombre}: {len(deals)} idas y vueltas")

    vistos = estado.setdefault("vistos", {})
    nuevos = {}
    for origen_nombre, deals in por_origen.items():
        for clave, o in deals.items():
            viejo = vistos.get(clave)
            if viejo is None:
                es_nuevo = True
            else:
                try:
                    edad_h = (ahora - datetime.fromisoformat(viejo["visto"])).total_seconds() / 3600
                except Exception:
                    edad_h = 999
                # se vuelve a avisar al menos una vez al día aunque siga igual
                es_nuevo = (edad_h >= 24
                            or o["precio"] < float(viejo.get("precio", 0)) * 0.9)
            if not es_nuevo:
                continue
            cat_clave, _ = categoria_de(o)
            if not cat_clave:
                continue
            o["_cat"] = cat_clave
            nuevos.setdefault((origen_nombre, cat_clave), []).append(o)

    if seco:
        for (origen_nombre, cat), lista in sorted(nuevos.items()):
            for o in lista:
                print(f"[{origen_nombre}] {cat}: {o['ciudad']} {o['precio']} EUR "
                      f"{o['salida']}..{o['vuelta']} ({o['dias']}d) {o['url']}")
        print("total nuevos:", sum(len(v) for v in nuevos.values()), "de", total)
        return

    if not nuevos:
        log("sin vuelos nuevos que avisar")
    else:
        for origen_nombre in FUENTES:
            elegidos = []
            for cat_clave, _cat_nombre in _orden_categorias():
                grupo = sorted(nuevos.get((origen_nombre, cat_clave), []),
                               key=lambda x: x["precio"])
                aceptados = 0
                for o in grupo[:1]:
                    if aceptados >= MAX_POR_CATEGORIA:
                        break
                    d1 = datetime.strptime(o["salida"], "%Y-%m-%d").date()
                    d2 = datetime.strptime(o["vuelta"], "%Y-%m-%d").date()
                    try:
                        o["paquete"] = paquetes.mejor(
                            paquetes.buscar(o["origen"], o["destino"], d1, d2))
                    except Exception:
                        o["paquete"] = None
                    time.sleep(5)   # no saturar la API de paquetes de Skyscanner
                    dias = max(1, (d2 - d1).days)
                    exotico = o["destino"] in EXOTICOS
                    pq = o.get("paquete")
                    pq_eco = bool(pq and pq["precio"] <= dias * (
                        PAQUETE_MAX_DIA_EXOTICO if exotico else PAQUETE_MAX_DIA))
                    vuelo_eco = (o["precio"] <= VUELO_EXOTICO_MAX if exotico
                                 else o["precio"] < VUELO_SOLO_MAX)
                    if not pq_eco:
                        o["paquete"] = None
                    if pq_eco or vuelo_eco:
                        elegidos.append(o)
                        aceptados += 1
            if not elegidos:
                continue
            texto = mensaje(origen_nombre, elegidos)
            if enviar(token, chat, texto):
                # se marcan todas las vistas de ese origen: solo se avisa de
                # los mejores huecos y no se va rellenando con el resto
                for o in por_origen.get(origen_nombre, {}).values():
                    vistos[o["clave"]] = {"precio": o["precio"],
                                          "visto": ahora.isoformat(timespec="seconds")}
                log(f"avisado {origen_nombre}: {len(elegidos)} vuelos")

    # limpiar vistos antiguos (>90 días)
    limite = ahora.timestamp() - 90 * 86400
    for k in list(vistos):
        try:
            if datetime.fromisoformat(vistos[k]["visto"]).timestamp() < limite:
                vistos.pop(k, None)
        except Exception:
            pass
    estado["ultimo"] = ahora.isoformat(timespec="seconds")
    guardar_estado(estado)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seco", action="store_true", help="no enviar a Telegram")
    args = ap.parse_args()
    una_pasada(seco=args.seco)


if __name__ == "__main__":
    main()
