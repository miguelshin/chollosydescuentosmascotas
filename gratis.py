# -*- coding: utf-8 -*-
"""
Juegos gratis nuevos en Epic Games Store y Steam (100% de descuento).

- Epic: API pública de promociones (juegos gratis vigentes).
- Steam: búsqueda de especiales gratuitos (-100%) en la tienda española.
Guarda lo ya avisado en data/gratis_estado.json para no repetir y manda un
mensaje a Telegram solo con lo nuevo.

Uso:
    python gratis.py            # busca y avisa de lo nuevo
    python gratis.py --seco     # solo muestra, sin enviar
"""
import argparse
import html as _html
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

import duplicados
import puente

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "data" / "gratis_estado.json"
LOG = BASE / "data" / "gratis.log"
CABECERAS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
    "Accept-Language": "es-ES,es;q=0.9",
}
EPIC = ("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
        "?locale=es-ES&country=ES&allowCountries=ES")
STEAM = "https://store.steampowered.com/search/?maxprice=free&specials=1&cc=ES&l=spanish"


def log(msg):
    linea = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(linea, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def _iso_fecha(s):
    try:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    except Exception:
        return None


def epic_gratis():
    out = []
    try:
        r = requests.get(EPIC, headers=CABECERAS, timeout=25)
        if r.status_code != 200:
            log(f"Epic HTTP {r.status_code}")
            return out
        d = r.json()
        ahora = datetime.now(timezone.utc)
        for e in d["data"]["Catalog"]["searchStore"]["elements"]:
            prom = e.get("promotions") or {}
            ofertas = prom.get("promotionalOffers") or []
            vigente = None
            for bloque in ofertas:
                for of in bloque.get("promotionalOffers") or []:
                    ds = of.get("discountSetting") or {}
                    if ds.get("discountPercentage") != 0:
                        continue
                    ini, fin = _iso_fecha(of.get("startDate")), _iso_fecha(of.get("endDate"))
                    if fin and fin <= ahora:
                        continue
                    if ini and ini > ahora:
                        continue
                    vigente = (ini, fin)
                    break
                if vigente:
                    break
            if not vigente:
                continue
            slug = e.get("productSlug") or e.get("urlSlug")
            if isinstance(slug, list):
                slug = slug[0] if slug else None
            if not slug:
                slug = e.get("urlSlug")
            titulo = _html.unescape(e.get("title") or "").strip()
            if not titulo or not slug:
                continue
            url = f"https://store.epicgames.com/es-ES/p/{slug}"
            imgs = e.get("keyImages") or []
            img = next((i.get("url") for i in imgs if i.get("type") == "OfferImageWide"), None) \
                or next((i.get("url") for i in imgs if i.get("url")), None)
            ini, fin = vigente
            out.append({
                "plataforma": "Epic Games",
                "clave": f"epic:{e.get('id') or titulo}",
                "titulo": titulo,
                "url": url,
                "imagen": img,
                "hasta": fin.astimezone().strftime("%d/%m %H:%M") if fin else None,
                "descripcion": (e.get("description") or "")[:180],
            })
    except Exception as ex:
        log(f"Epic error: {type(ex).__name__}")
    return out


def steam_gratis():
    out = []
    try:
        r = requests.get(STEAM, headers=CABECERAS, timeout=25)
        if r.status_code != 200:
            log(f"Steam HTTP {r.status_code}")
            return out
        soup = BeautifulSoup(r.text, "html.parser")
        for row in soup.select("a.search_result_row"):
            disc = row.select_one(".discount_pct")
            if not disc or "-100%" not in disc.get_text(" ", strip=True):
                continue
            t = row.select_one(".title")
            titulo = t.get_text(" ", strip=True) if t else ""
            href = (row.get("href") or "").split("?")[0]
            appid = row.get("data-ds-appid") or (re.search(r"/app/(\d+)", href).group(1)
                                                 if re.search(r"/app/(\d+)", href) else None)
            if not titulo or not href:
                continue
            img_el = row.select_one(".search_capsule img") or row.select_one("img")
            img = img_el.get("src") if img_el else None
            if img and img.startswith("//"):
                img = "https:" + img
            out.append({
                "plataforma": "Steam",
                "clave": f"steam:{appid or titulo}",
                "titulo": titulo,
                "url": href,
                "imagen": img,
                "hasta": None,
                "descripcion": "",
            })
    except Exception as ex:
        log(f"Steam error: {type(ex).__name__}")
    return out


def cargar_estado():
    if ESTADO.exists():
        try:
            return json.loads(ESTADO.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"vistos": {}, "ultimo": None}


def guardar_estado(e):
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def enviar(token, chat, texto):
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": texto[:4090],
                                "disable_web_page_preview": True}, timeout=30)
        return r.status_code == 200
    except Exception as ex:
        log(f"telegram error: {type(ex).__name__}")
        return False


def titulos_chollometro_gratis():
    """Títulos de la categoría 'gratis' de Chollometro (para no repetir
    juegos que ya están publicados allí). Devuelve None si falla."""
    try:
        r = puente.enviar("html_url", url="https://www.chollometro.com/categorias/gratis",
                          espera_ms=4000, scroll=True, espera=120)
        if not r.get("ok"):
            log(f"Chollometro gratis falló: {r.get('error')}")
            return None
        html = ((r.get("data") or {}).get("html") or "")
        soup = BeautifulSoup(html, "html.parser")
        out = []
        for c in soup.select(".threadListCard"):
            a = c.select_one("a.thread-title")
            if a:
                t = a.get_text(" ", strip=True)
                if t and t not in out:
                    out.append(t)
        return out
    except Exception as ex:
        log(f"Chollometro gratis error: {type(ex).__name__}")
        return None


def ya_en_chollometro(titulo):
    """Devuelve la oferta de Chollometro si este juego ya está publicado ahí."""
    norm = duplicados.normaliza(titulo)
    utiles = [w for w in norm.split()
              if len(w) >= 3 and w not in duplicados.GENERICAS]
    q = " ".join(utiles[:3]) or titulo
    try:
        ofertas = duplicados.buscar(q)
    except Exception as ex:
        log(f"Chollometro falló para '{titulo[:40]}': {type(ex).__name__}")
        raise
    for o in ofertas:
        if duplicados.parecido(titulo, o.get("titulo") or ""):
            return o
    if len(utiles) > 1:
        try:
            extra = duplicados.buscar(utiles[0])
        except Exception:
            extra = []
        for o in extra:
            if duplicados.parecido(titulo, o.get("titulo") or ""):
                return o
    return None


def una_pasada(seco=False):
    estado = cargar_estado()
    vistos = estado.setdefault("vistos", {})
    ahora = datetime.now()
    todos = epic_gratis() + steam_gratis()
    titulos_gratis = titulos_chollometro_gratis()
    nuevos = []
    for it in todos:
        if it["clave"] in vistos:
            continue
        # no enviar si ya está en Chollometro (categoría gratis o búsqueda)
        ya = None
        for tc in (titulos_gratis or []):
            if duplicados.parecido(it["titulo"], tc):
                ya = {"titulo": tc, "precio": "gratis", "tienda": "Chollometro gratis", "estado": ""}
                break
        if not ya:
            try:
                ya = ya_en_chollometro(it["titulo"])
            except Exception:
                log(f"descartado sin comprobar Chollometro: {it['titulo'][:45]}")
                continue
        if ya:
            log(f"ya está en Chollometro: {it['titulo'][:45]} | "
                f"{ya.get('precio')} {ya.get('tienda') or ''} {ya.get('estado') or ''}")
            vistos[it["clave"]] = {"titulo": it["titulo"],
                                   "visto": ahora.isoformat(timespec="seconds"),
                                   "en_chollometro": True}
            continue
        nuevos.append(it)
    log(f"encontrados {len(todos)} gratis, nuevos {len(nuevos)}")
    if seco:
        for it in nuevos:
            print(f"[{it['plataforma']}] {it['titulo']} | {it['url']} | hasta {it.get('hasta')}")
        return
    if nuevos:
        lineas = ["🎮 Juegos gratis nuevos detectados", ""]
        for it in nuevos:
            lineas.append(f"• {it['titulo']} — {it['plataforma']}")
            if it.get("hasta"):
                lineas.append(f"  ⏳ Gratis hasta {it['hasta']}")
            if it.get("descripcion"):
                lineas.append(f"  {it['descripcion']}")
            lineas.append("  🔗 " + it["url"])
        texto = "\n".join(lineas).strip()
        if len(texto) > 4090:
            texto = texto[:4050] + "\n…"
        try:
            import yaml
            c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
            tg = c["telegram"]
            token, chat = tg["bot_token"].strip(), str(tg["chat_id"]).strip()
            if enviar(token, chat, texto):
                for it in nuevos:
                    vistos[it["clave"]] = {"titulo": it["titulo"], "visto": ahora.isoformat(timespec="seconds")}
                log(f"avisados {len(nuevos)} juegos gratis")
        except Exception as ex:
            log(f"no se pudo enviar: {type(ex).__name__}")
    estado["ultimo"] = ahora.isoformat(timespec="seconds")
    guardar_estado(estado)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seco", action="store_true")
    args = ap.parse_args()
    una_pasada(seco=args.seco)


if __name__ == "__main__":
    main()
