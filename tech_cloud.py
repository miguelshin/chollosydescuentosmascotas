# -*- coding: utf-8 -*-
"""
Vigilante de ofertas de tecnología/gaming EN LA NUBE (GitHub Actions).

Cubre las tiendas que responden desde un runner:
  - MediaMarkt (con Playwright headless)
  - GAME (HTTP / Playwright)
Comprueba duplicados leyendo la búsqueda de Chollometro (HTML renderizado).

No cubre PcComponentes, Amazon, Miravia, El Corte Inglés ni Carrefour (bloquean
la nube); de esas se encarga el vigilante local cuando el PC está encendido.

Flujo por candidato:
  1. precioreal: categorías con >=15 % de bajada y sin marca de "En Chollometro"
  2. ficha de precioreal -> mejor oferta nueva de MediaMarkt/GAME
  3. resolver enlace de la tienda y leer precio en la ficha real
  4. control de calidad (precioreal.veredicto) y duplicado (Chollometro)
  5. propuesta por Telegram con foto y botones
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus, urlparse, urlunparse

from bs4 import BeautifulSoup

import duplicados
import finder
import ofertas_tech
import precioreal
import proponer
import tiendas

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "data" / "tech_cloud_estado.json"

TIENDAS_NUBE = {"mediamarkt", "game", "amazon"}
MIN_ENTRE = 20 * 60
DIAS_REPETIR = 7
MAX_EVALUAR = 60


def buscar_amazon(cand, precio_ref):
    """Busca el producto en Amazon con el adaptador de siempre (best-effort).
    Devuelve (url, titulo, precio, anterior, imagen) o None si no lo encuentra
    o si Amazon bloquea la petición."""
    try:
        deals, _err = finder.buscar_amazon(
            {"busqueda": "https://www.amazon.es/s?k={q}"}, cand["nombre"])
    except Exception:
        return None
    if not deals:
        return None
    for d in deals:
        try:
            if abs(d["precio"] - precio_ref) > max(0.6, precio_ref * 0.04):
                continue
        except Exception:
            continue
        if not duplicados.parecido(cand["nombre"], d.get("titulo") or ""):
            continue
        return (d["url"], d.get("titulo") or cand["nombre"], d["precio"],
                d.get("precio_anterior"), d.get("imagen"))
    return None


def log(msg):
    print(f"{datetime.now():%Y-%m-%d %H:%M} nube: {msg}", flush=True)


def cargar_estado():
    if ESTADO.exists():
        try:
            return json.loads(ESTADO.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"propuestas": {}, "ultima": None}


def guardar_estado(e):
    e["propuestas"] = dict(sorted(e.get("propuestas", {}).items(),
                                  key=lambda kv: kv[1])[-300:])
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def _fecha(txt):
    try:
        return datetime.fromisoformat(txt)
    except (TypeError, ValueError):
        return None


def en_silencio():
    # hora peninsular española, no la UTC del runner
    try:
        from zoneinfo import ZoneInfo
        h = datetime.now(ZoneInfo("Europe/Madrid")).hour
    except Exception:
        h = (datetime.utcnow().hour + 1) % 24
    return h >= 23 or h < 7


def puede_empezar(estado):
    ultima = _fecha(estado.get("ultima"))
    return not (ultima and datetime.now() - ultima < timedelta(seconds=MIN_ENTRE))


def parecidas_chollometro(page, titulo, precio):
    """Lee la búsqueda de Chollometro y aplica la regla de duplicados."""
    q = " ".join([w for w in duplicados.normaliza(titulo).split()
                  if w not in duplicados.GENERICAS][:3])
    page.goto(f"https://www.chollometro.com/search?q={quote_plus(q)}",
              wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(2500)
    soup = BeautifulSoup(page.content(), "html.parser")
    ofertas = []
    for c in soup.select(".threadListCard"):
        a = c.select_one("a.thread-title")
        if not a:
            continue
        estado = c.select_one(".chip span")
        estado_txt = estado.get_text(" ", strip=True) if estado else ""
        p = c.select_one(".thread-price")
        if not p:
            p = next((s for s in c.select("span[class*='text--b']")
                      if "€" in s.get_text()), None)
        if not p:
            continue
        try:
            pr = finder.to_float(re.search(r"[\d.]+,\d{2}", p.get_text()).group(0))
        except Exception:
            continue
        ofertas.append({
            "titulo": a.get_text(" ", strip=True),
            "precio": pr,
            "activa": not estado_txt.lower().startswith("termin"),
            "estado": estado_txt,
        })
    parecidas = [o for o in ofertas if duplicados.parecido(titulo, o["titulo"])]
    activas = [o for o in parecidas if o["activa"]]
    cands = sorted(activas, key=lambda o: o["precio"])
    for o in cands:
        if abs(o["precio"] - precio) <= max(0.6, precio * 0.05):
            return {"ok": False, "motivo": f"ya está publicada a {o['precio']:.2f} € "
                                           f"({o['estado']})"}
    if cands:
        mejor = cands[0]
        if (mejor["precio"] - precio) > max(1.0, mejor["precio"] * 0.05):
            return {"ok": True, "mas_barata": True,
                    "nota": f"la más barata activa está a "
                            f"{mejor['precio']:.2f} €; la nuestra es más barata"}
        return {"ok": False, "motivo": f"hay ofertas activas a {mejor['precio']:.2f} € "
                                       f"y la nuestra no es claramente más barata"}
    return {"ok": True}


def resolver_enlace(page, salida):
    """Abre el enlace firmado de precioreal y devuelve (url_final, html)."""
    if salida.startswith("/"):
        salida = "https://www.precioreal.com" + salida
    page.goto(salida, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(3500)
    url = page.url
    return url, page.content()


def limpiar(url):
    p = urlparse(url)
    return urlunparse((p.scheme, p.netloc, p.path, "", "", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=15)
    ap.add_argument("--paginas", type=int, default=1)
    ap.add_argument("--desde", type=int, default=1)
    args = ap.parse_args()

    if en_silencio():
        log("horario nocturno: no busco")
        return
    estado = cargar_estado()
    if not puede_empezar(estado):
        log("última propuesta hace menos de 20 min: no busco")
        return

    token, chat = proponer.cargar_cfg()
    from vigilar_ofertas import avisar
    try:
        from zoneinfo import ZoneInfo
        hora = datetime.now(ZoneInfo("Europe/Madrid")).strftime("%H:%M")
    except Exception:
        hora = datetime.now().strftime("%H:%M")
    avisar(token, chat, f"🔎 Buscando ofertas (nube)… ({hora})")
    desde = int(estado.get("pagina") or args.desde)
    try:
        cands = ofertas_tech.descubrir(args.min, args.paginas, desde)
    except Exception as e:
        log(f"descubrir falló: {type(e).__name__}")
        avisar(token, chat, "— No se encontró nada (nube): fallo al buscar.")
        return
    log(f"{len(cands)} candidatos (páginas {desde}-{desde + args.paginas - 1})")
    estado["pagina"] = (desde + args.paginas) if (desde + args.paginas) <= 24 else 1
    guardar_estado(estado)
    if not cands:
        avisar(token, chat, "— No se encontró nada (nube) que pase el filtro.")
        return

    enviadas = 0

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
            locale="es-ES", viewport={"width": 1366, "height": 900},
            extra_http_headers={"Accept-Language": "es-ES,es;q=0.9"})
        page = ctx.new_page()

        for cand in cands[:MAX_EVALUAR]:
            try:
                f = precioreal.ficha(cand["url"])
            except Exception:
                continue
            of = next((o for o in f["ofertas"]
                       if o["condicion"] == "new" and not o["marketplace"]
                       and o["tienda"] in TIENDAS_NUBE and o["salida"]
                       and o["stock"] != "out"), None)
            if not of:
                continue
            oid = hashlib.md5((of["tienda"] + cand["url"]).encode()).hexdigest()[:12]
            if any(k.startswith(oid) for k in estado["propuestas"]):
                log(f"repetida: {cand['nombre'][:40]}")
                continue
            html = None
            imagen = None
            if of["tienda"] == "amazon":
                res = buscar_amazon(cand, of["precio"])
                if not res:
                    log(f"amazon no responde o no lo encuentro: {cand['nombre'][:30]}")
                    continue
                final, titulo_amz, precio, anterior, imagen = res
            else:
                try:
                    final, html = resolver_enlace(page, of["salida"])
                except Exception as e:
                    log(f"abrir tienda {cand['nombre'][:30]}: {type(e).__name__}")
                    continue
                final = limpiar(final)
                precio = tiendas.precio_html(final, html)
                anterior = tiendas.precio_anterior(final, html)
            if not precio or abs(precio - of["precio"]) > max(0.5, of["precio"] * 0.03):
                log(f"precio no coincide {cand['nombre'][:30]}: "
                    f"{precio} vs {of['precio']}")
                continue

            v = precioreal.veredicto(cand["url"], precio, of["tienda"])
            if not v.get("buena"):
                log(f"descartada {cand['nombre'][:40]}: "
                    + "; ".join(v.get("motivos") or [])[:90])
                continue

            nombre = cand["nombre"]
            try:
                tt = tiendas.titulo_producto(html) if html else None
            except Exception:
                tt = None
            if tt and nombre.lower() in tt.lower() and len(tt) <= len(nombre) + 45:
                nombre = tt

            try:
                dup = parecidas_chollometro(page, nombre, precio)
            except Exception as e:
                log(f"duplicados {nombre[:30]}: {type(e).__name__}")
                continue
            if not dup.get("ok"):
                log(f"descartada {nombre[:40]}: {dup.get('motivo')}")
                continue
            # precioreal avisa de que esa oferta ya está publicada: solo
            # seguimos si somos claramente más baratos que una oferta activa
            if of.get("en_chollometro") and not dup.get("mas_barata"):
                log(f"descartada {nombre[:40]}: precioreal la marca como ya publicada")
                continue

            d = {
                "id": oid,
                "tienda": of["tienda"],
                "titulo": nombre,
                "url": final,
                "precio": precio,
                "precio_anterior": anterior,
                "categoria": "gaming",
                "envio_gratis": of["envio_gratis"],
                "imagen": tiendas.imagen_de(html, final) if html else imagen,
                "fecha": datetime.now().isoformat(timespec="seconds"),
            }
            chk = {"ok": True, "motivos": [], "precioreal": v,
                   "notas": list(v.get("notas") or [])}
            if dup.get("nota"):
                chk["notas"].append(dup["nota"])
            proponer.enviar(d, chk, token, chat)
            estado["propuestas"][oid] = d["fecha"]
            estado["ultima"] = d["fecha"]
            guardar_estado(estado)
            log(f"propuesta enviada: {of['tienda']} {precio:.2f} € {nombre[:50]}")
            enviadas += 1

        browser.close()

    if enviadas == 0:
        avisar(token, chat, "— No se encontró nada (nube) que pase el filtro.")


if __name__ == "__main__":
    main()
