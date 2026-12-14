# -*- coding: utf-8 -*-
"""
Rastreador de ofertas.
Lee config.yaml, busca en las tiendas configuradas, filtra por palabras
clave / descuento / precio y guarda los resultados en data/pending.json.

Uso:
    python finder.py            # busca y añade nuevas ofertas a pendientes
    python finder.py --dry-run  # solo imprime, no guarda nada
"""
import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

import requests
import yaml

BASE = Path(__file__).parent
DATA = BASE / "data"
PENDING = DATA / "pending.json"
SEEN = DATA / "seen.json"

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

# ------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------

def load_json(path, default):
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, obj):
    DATA.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def to_float(texto):
    """'1.234,56 €' -> 1234.56"""
    if not texto:
        return None
    t = re.sub(r"[^\d.,]", "", str(texto)).strip()
    if not t:
        return None
    if "," in t and "." in t:
        if t.rfind(",") > t.rfind("."):
            t = t.replace(".", "").replace(",", ".")
        else:
            t = t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def fetch(url, timeout=20, referer=None):
    h = dict(HEADERS)
    if referer:
        h["Referer"] = referer
    r = requests.get(url, headers=h, timeout=timeout)
    # algunas tiendas no declaran charset y requests asume latin-1 -> acentos rotos
    enc = (r.encoding or "").lower()
    if enc in ("iso-8859-1", "latin-1", "") and r.content:
        r.encoding = r.apparent_encoding or "utf-8"
    return r


def normaliza(s):
    """'Pienso Hipoalergénico' -> 'pienso hipoalergenico'"""
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def coincide(titulo, palabras):
    """Devuelve la primera palabra clave que aparezca en el título, o None."""
    t = normaliza(titulo)
    for p in palabras:
        if normaliza(p) in t:
            return p
    return None


def precio_actual(url):
    """Lee el precio actual de la página de un producto.
    Devuelve (precio, precio_anterior) o (None, None) si no se puede."""
    from bs4 import BeautifulSoup
    import json as _json
    try:
        r = fetch(url)
        if r.status_code != 200 or len(r.content) < 20_000:
            raise ValueError("página no válida")
    except Exception:
        # respaldo con navegador (Amazon y tiendas con anti-bot)
        try:
            import browser
            html = browser.fetch_html(url)
        except Exception:
            return None, None
        soup = BeautifulSoup(html, "html.parser")
    else:
        soup = BeautifulSoup(r.text, "html.parser")

    # 1) MediaMarkt: precio de venta y precio tachado en campos propios
    #    (antes que el JSON-LD, que aquí devuelve el precio tachado)
    if "mediamarkt." in url:
        entero = soup.select_one('[data-test="branded-price-whole-value"]')
        deci = soup.select_one('[data-test="branded-price-decimal-value"]')
        if entero and deci:
            izq = re.sub(r"\D", "", entero.get_text(strip=True))
            der = re.sub(r"\D", "", deci.get_text(strip=True))
            p = to_float(f"{izq}.{der}") if izq and der else None
            tachado = soup.select_one('[data-test="mms-strike-price-type-xop"]')
            ant = to_float(tachado.get_text(" ", strip=True)) if tachado else None
            if p:
                return p, ant

    # 2) JSON-LD de producto
    for bloque in soup.find_all("script", type="application/ld+json"):
        try:
            datos = _json.loads(bloque.string or "")
        except Exception:
            continue
        for it in (datos if isinstance(datos, list) else [datos]):
            if not isinstance(it, dict) or it.get("@type") != "Product":
                continue
            ofertas = it.get("offers") or {}
            if isinstance(ofertas, list):
                ofertas = ofertas[0] if ofertas else {}
            p = to_float(ofertas.get("price") or ofertas.get("lowPrice"))
            if p:
                return p, None

    # 3) microdatos / tiendas tipo Iskaypet
    el = soup.select_one('[itemprop="price"]')
    if el:
        p = to_float(el.get("content") or el.get_text())
        if p:
            return p, None

    el = soup.select_one("[data-min-price]")
    if el:
        p = to_float(el.get("data-min-price"))
        if p:
            return p, None

    # 3) el primer precio del HTML
    import re as _re
    m = _re.search(r"(\d+[.,]\d{2})\s*€", soup.get_text(" ", strip=True))
    if m:
        return to_float(m.group(1)), None
    return None, None


def precio_habitual_iskaypet(url):
    """Lee de la ficha 'Precio anterior X €, precio final Y €'.
    Devuelve (anterior, final) o (None, None)."""
    try:
        r = fetch(url)
        if r.status_code != 200:
            return None, None
        m = re.search(r"Precio anterior\s*([\d.,]+)\s*€\s*,?\s*precio final\s*([\d.,]+)\s*€",
                      r.text, re.I)
        if m:
            return to_float(m.group(1)), to_float(m.group(2))
        # alternativa: precio tachado (<del>, <s>) + precio actual
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, "html.parser")
        tachado = soup.select_one("del, s, [class*='old-price'], [class*='strike']")
        actual = soup.select_one('[itemprop="price"]')
        if tachado and actual:
            return to_float(tachado.get_text()), to_float(actual.get("content")
                                                          or actual.get_text())
    except Exception:
        pass
    return None, None


def buscar_aliexpress(cfg_tienda, q):
    """AliExpress: los productos vienen en el JSON embebido 'itemList'."""
    import json as _json
    slug = re.sub(r"\s+", "-", (q or "").strip().lower())
    url = cfg_tienda["busqueda"].format(q=slug)
    r = None
    for intento in range(2):
        r = fetch(url, timeout=25, referer="https://es.aliexpress.com/")
        if r.status_code == 200 and '"itemList"' in r.text:
            break
        time.sleep(4 + intento * 4)   # AliExpress bloquea si se va rápido
    if r.status_code != 200:
        return [], f"HTTP {r.status_code}"

    m = re.search(r'"itemList"\s*:\s*', r.text) if '"itemList"' in r.text else None
    if not m:
        # respaldo: navegador real (AliExpress bloquea peticiones simples)
        try:
            import browser
            html = browser.fetch_html(url, esperar="body")
            m = re.search(r'"itemList"\s*:\s*', html)
            if not m:
                return [], "sin itemList (bloqueo)"
            r = type("R", (), {"text": html})()
        except Exception as e:
            return [], f"bloqueo y navegador falló: {type(e).__name__}"
    try:
        datos, _ = _json.JSONDecoder().raw_decode(r.text[r.text.find("{", m.end()):])
    except Exception as e:
        return [], f"JSON no parseable: {type(e).__name__}"

    deals = []
    for it in datos.get("content", []):
        pid = it.get("productId")
        titulo = (it.get("title") or {}).get("displayTitle")
        precios = it.get("prices") or {}
        venta = precios.get("salePrice") or {}
        precio = venta.get("minPrice")
        desc = venta.get("discount")
        if not (pid and titulo and precio):
            continue
        # en AliExpress solo viene el % de descuento: el precio habitual es estimado
        ant = round(precio / (1 - desc / 100), 2) if desc else None
        img = (it.get("image") or {}).get("imgUrl")
        if img and img.startswith("//"):
            img = "https:" + img
        d = make_deal("aliexpress", titulo, f"https://es.aliexpress.com/item/{pid}.html",
                      precio, ant, desc, imagen=img)
        if d:
            d["anterior_estimado"] = True
            deals.append(d)
    return deals, None


def imagen_og(url, timeout=15):
    """Obtiene la imagen principal de la página de un producto.
    Prueba og:image, twitter:image y, si no hay, itemprop="image"."""
    try:
        r = fetch(url, timeout=timeout)
        if r.status_code != 200:
            return None
        html = r.text[:600000]
        patrones = [
            r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']',
            r'<meta[^>]+itemprop=["\']image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<img[^>]+itemprop=["\']image["\'][^>]+src=["\']([^"\']+)["\']',
            r'<img[^>]+src=["\']([^"\']+)["\'][^>]+itemprop=["\']image["\']',
        ]
        for pat in patrones:
            m = re.search(pat, html, re.I)
            if m:
                from html import unescape
                return unescape(m.group(1))
        return None
    except Exception:
        return None


INGLES = {"the", "and", "with", "for", "dogs", "cats", "food", "dry", "wet",
          "chicken", "beef", "salmon", "grain", "free", "puppy", "kitten",
          "senior", "adult", "small", "medium", "large", "breed", "pack",
          "toys", "beds", "litter", "bowl", "leash", "collar", "harness",
          "treats", "chew", "healthy", "natural", "best", "size", "weight",
          "lbs", "oz", "made", "usa", "flavor", "diet", "care", "control"}

ESPANOL = {"para", "con", "de", "del", "y", "el", "la", "los", "las", "un",
           "una", "pienso", "gatos", "gato", "perros", "perro", "cachorro",
           "cachorros", "comida", "arena", "juguete", "juguetes", "cama",
           "antiparasitario", "adulto", "adultos", "humeda", "húmeda",
           "sobre", "latas", "lata", "snacks", "galletas", "lecho",
           "esterilizado", "senior", "cachorro", "kg", "g"}


def es_ingles(titulo):
    """Solo si hay muchas palabras inglesas y casi ninguna española."""
    t = (titulo or "").lower()
    if any(c in t for c in "áéíóúñ¿¡"):
        return False
    palabras = re.findall(r"[a-z]+", t)
    if not palabras:
        return False
    inglesas = sum(1 for p in palabras if p in INGLES)
    espanolas = sum(1 for p in palabras if p in ESPANOL)
    if espanolas >= 2:
        return False
    return inglesas >= 3 and (inglesas / len(palabras)) > 0.2


def variantes_iskaypet(url):
    """Lista de variantes de la ficha: tamaño, precio y promo de cada una."""
    out = []
    try:
        r = fetch(url)
        if r.status_code != 200:
            return out
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, "html.parser")
        for el in soup.select("[aria-label]"):
            aria = el.get("aria-label") or ""
            m = re.search(r"([\d.,]+\s*(?:kg|g|ml|l))\s*,\s*([\d.,]+)\s*€", aria, re.I)
            if not m:
                continue
            promo = None
            if "promoción disponible" in aria.lower():
                promo = aria.split("Promoción disponible", 1)[1].strip(" ,")
            out.append({"formato": m.group(1), "precio": to_float(m.group(2)),
                        "promo": promo})
    except Exception:
        pass
    return out


def variante_iskaypet(url, precio):
    """Devuelve el tamaño (ej. '3 kg') cuya variante coincide con el precio."""
    try:
        r = fetch(url)
        if r.status_code != 200:
            return None
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, "html.parser")
        for el in soup.select("[aria-label]"):
            aria = el.get("aria-label") or ""
            m = re.search(r"([\d.,]+\s*(?:kg|g|ml|l))\s*,\s*([\d.,]+)\s*€", aria, re.I)
            if not m:
                continue
            tamano, p = m.group(1), to_float(m.group(2))
            if p and precio and abs(p - precio) <= max(0.05, precio * 0.015):
                return tamano.replace(" ", " ")
    except Exception:
        pass
    return None


def make_deal(tienda, titulo, url, precio, precio_anterior=None,
              descuento=None, categoria=None, imagen=None):
    titulo = re.sub(r"\s+", " ", titulo or "").strip()
    if not url or not titulo:
        return None
    if precio is None:
        return None
    if precio_anterior and precio_anterior <= precio:
        precio_anterior = None
    if descuento is None and precio and precio_anterior and precio_anterior > precio:
        descuento = round((1 - precio / precio_anterior) * 100)
    deal_id = hashlib.md5(url.split("?")[0].encode()).hexdigest()[:12]
    return {
        "id": deal_id,
        "tienda": tienda,
        "titulo": titulo[:160],
        "url": url,
        "precio": precio,
        "precio_anterior": precio_anterior,
        "descuento": descuento,
        "categoria": categoria,
        "imagen": imagen or None,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "estado": "pendiente",   # pendiente -> aprobada / descartada
    }

# ------------------------------------------------------------
# Adaptadores por tipo de tienda
# ------------------------------------------------------------

def _parse_amazon(html):
    """Extrae ofertas del HTML de resultados de Amazon."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    deals = []
    for card in soup.select('div[data-component-type="s-search-result"]'):
        asin = card.get("data-asin")
        if not asin:
            continue
        h2 = card.select_one("h2")
        link = h2.find_parent("a") if h2 else None
        if link is None:
            link = card.select_one("a.a-link-normal[href]")
        titulo = h2.get_text(" ", strip=True) if h2 else None
        if not titulo or not link:
            continue
        href = link.get("href", "")
        url = "https://www.amazon.es" + href if href.startswith("/") else href
        price_el = card.select_one('span.a-price:not([data-a-strike]) .a-offscreen')
        if price_el is None:
            price_el = card.select_one(".a-price .a-offscreen")
        precio = to_float(price_el.get_text()) if price_el else None
        if precio is None:
            continue
        # precio anterior real (el tachado); ojo: .a-text-price también
        # incluye el precio por kg, por eso se filtra por data-a-strike
        strike_el = card.select_one('span.a-price[data-a-strike="true"] .a-offscreen')
        anterior = to_float(strike_el.get_text()) if strike_el else None
        desc = None
        real = False
        if anterior and anterior > precio:
            desc = round((1 - precio / anterior) * 100)
            real = True          # el tachado de Amazon sí es precio de referencia
        else:
            anterior = None
            txt = card.get_text(" ", strip=True)
            m = re.search(r"(?:Ahorra|Ahorrar)\s+(\d{1,2})%", txt) or \
                re.search(r"-(\d{1,2})%", txt)
            if m:
                desc = int(m.group(1))
        img_el = card.select_one("img.s-image")
        imagen = img_el.get("src") if img_el else None
        d = make_deal("amazon", titulo, url, precio, anterior, desc,
                      imagen=imagen)
        if d and real:
            d["precio_anterior_real"] = True
        deals.append(d)
    return [d for d in deals if d]


def buscar_amazon(cfg_tienda, q):
    url = cfg_tienda["busqueda"].format(q=requests.utils.quote(q))
    r = fetch(url)
    if r.status_code == 200 and len(r.content) > 100_000:
        deals = _parse_amazon(r.text)
        if deals:
            return deals, None
    # respaldo: Amazon a veces sirve una página anti-bot de pocos KB
    try:
        import browser
        html = browser.fetch_html(url, esperar='div[data-component-type="s-search-result"]')
        deals = _parse_amazon(html)
        if deals:
            return deals, None
        return [], "sin resultados (posible bloqueo)"
    except Exception as e:
        return [], f"HTTP {r.status_code}, navegador falló: {type(e).__name__}"


def parse_bloque_precio(texto):
    """MediaMarkt: '-33% 136,– € 136,00€ 89,90 € 89,90€ IVA incl.'
    -> (anterior=136.0, actual=89.9, descuento=33)"""
    if not texto:
        return None, None, None
    m = re.search(r"-(\d{1,3})\s?%", texto)
    desc = int(m.group(1)) if m else None
    # precios con formato '136,– €', '136,00€', '89,90 €'
    precios = re.findall(r"(\d{1,5}(?:[.,]\d{1,2})?)\s*,?\s*[–-]?\s*(?:€|(?=\s*€))", texto)
    vals = [to_float(p) for p in precios]
    vals = [v for v in vals if v]
    anterior = vals[0] if len(vals) >= 2 else None
    actual = vals[-1] if vals else None
    return anterior, actual, desc


def buscar_mediamarkt(cfg_tienda, q):
    """MediaMarkt: el bloque de precio trae '-33% <anterior> <actual>'.
    Se recorre cada enlace de producto y se busca su bloque de precio."""
    r = fetch(cfg_tienda["busqueda"].format(q=requests.utils.quote(q)))
    if r.status_code != 200:
        return [], f"HTTP {r.status_code}"
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(r.text, "html.parser")
    deals, vistos = [], set()
    for a in soup.select('a[href*="/es/product/"]'):
        href = a.get("href", "")
        if href in vistos:
            continue
        # título: h3 dentro del enlace o el texto del enlace
        h3 = a.select_one("h3") or a.find_parent().select_one("h3") if a.find_parent() else a.select_one("h3")
        titulo = (h3.get_text(" ", strip=True) if h3
                  else a.get_text(" ", strip=True))
        if not titulo or len(titulo) < 15:
            continue
        # bloque de precio: sube hasta encontrarlo
        nodo, texto_precio, imagen = a, None, None
        for _ in range(10):
            nodo = nodo.parent
            if nodo is None:
                break
            pb = nodo.select_one('[data-test="cofr-price mms-price"]')
            if pb:
                texto_precio = pb.get_text(" ", strip=True)
                img_el = nodo.select_one("img[src]")
                imagen = img_el.get("src") if img_el else None
                break
        anterior, actual, desc = parse_bloque_precio(texto_precio)
        if not actual:
            continue
        vistos.add(href)
        url = "https://www.mediamarkt.es" + href if href.startswith("/") else href
        d = make_deal("mediamarkt", titulo, url, actual, anterior, desc,
                      imagen=imagen)
        if d:
            deals.append(d)
    return deals, None


def buscar_jsonld(cfg_tienda, q):
    """MediaMarkt y similares: JSON-LD ItemList en la página de búsqueda."""
    r = fetch(cfg_tienda["busqueda"].format(q=requests.utils.quote(q)))
    if r.status_code != 200:
        return [], f"HTTP {r.status_code}"
    from bs4 import BeautifulSoup
    import json as _json
    soup = BeautifulSoup(r.text, "html.parser")
    deals = []
    for block in soup.find_all("script", type="application/ld+json"):
        try:
            data = _json.loads(block.string or "")
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for it in items:
            if not isinstance(it, dict) or it.get("@type") != "ItemList":
                continue
            for li in it.get("itemListElement", []):
                prod = li.get("item", li) if isinstance(li, dict) else {}
                nombre = prod.get("name")
                offers = prod.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                precio = to_float(offers.get("price"))
                url = prod.get("url")
                if nombre and precio and url:
                    deals.append(make_deal("mediamarkt", nombre, url, precio))
    return [d for d in deals if d], None


def buscar_woo(cfg_tienda, q):
    """Tiendas WordPress/WooCommerce: resultados en 'li.product'."""
    r = fetch(cfg_tienda["busqueda"].format(q=requests.utils.quote(q)))
    if r.status_code != 200:
        return [], f"HTTP {r.status_code}"
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(r.text, "html.parser")
    deals = []
    for card in soup.select("li.product, ul.products li"):
        link_el = card.select_one("a[href]")
        title_el = card.select_one(".woocommerce-loop-product__title, h2, .product-title")
        price_el = card.select_one(".price")
        if not (link_el and title_el and price_el):
            continue
        # precio nuevo = texto del .price sin el <del>
        precio_txt = price_el.get_text(" ", strip=True)
        del_el = price_el.select_one("del")
        if del_el:
            precio_txt = precio_txt.replace(del_el.get_text(" ", strip=True), "")
        precio = to_float(precio_txt)
        anterior = to_float(del_el.get_text()) if del_el else None
        if precio:
            deals.append(make_deal(None, title_el.get_text(" ", strip=True),
                                   link_el["href"], precio, anterior))
    return [d for d in deals if d], None


def _parse_pccomponentes(html):
    """Extrae ofertas del HTML de resultados de PcComponentes."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    deals, vistos = [], set()
    for a in soup.select("a[data-product-name]"):
        href = a.get("href", "")
        if not href or href in vistos:
            continue
        titulo = a.get("data-product-name") or a.get("title") or ""
        texto = a.get_text(" ", strip=True)
        precio = anterior = None
        m = re.search(r"(\d+[.,]\d{2})\s*€\s*PVPR\s*(\d+[.,]\d{2})\s*€", texto)
        if m:
            precio, anterior = to_float(m.group(1)), to_float(m.group(2))
        else:
            m2 = re.search(r"(\d+[.,]\d{2})\s*€", texto)
            if m2:
                precio = to_float(m2.group(1))
        if not precio or len(titulo) < 10:
            continue
        vistos.add(href)
        link = "https://www.pccomponentes.com" + href if href.startswith("/") else href
        # imagen: primer <img> del contenedor del producto
        imagen, nodo = None, a
        for _ in range(6):
            nodo = nodo.parent
            if nodo is None:
                break
            img_el = nodo.select_one("img[src], img[data-src]")
            if img_el:
                imagen = img_el.get("src") or img_el.get("data-src")
                break
        d = make_deal("pccomponentes", titulo, link, precio, anterior,
                      imagen=imagen)
        if d:
            deals.append(d)
    return deals


def buscar_pccomponentes(cfg_tienda, q):
    """PcComponentes está tras Cloudflare: si el requests simple falla (403),
    se reintenta con un navegador real (Playwright)."""
    url = cfg_tienda["busqueda"].format(q=requests.utils.quote(q))
    r = fetch(url, referer="https://www.pccomponentes.com/")
    if r.status_code == 200:
        deals = _parse_pccomponentes(r.text)
        if deals:
            return deals, None
    # respaldo: navegador real
    try:
        import browser
        html = browser.fetch_html(url, esperar="a[data-product-name]")
        deals = _parse_pccomponentes(html)
        if deals:
            return deals, None
        return [], "navegador sin resultados"
    except Exception as e:
        return [], f"HTTP {r.status_code} y navegador falló: {type(e).__name__}"


def _analizar_badge(badge):
    """Devuelve (descuento_directo, texto_promo).
    - '-20% Dto.'            -> (20, None)
    - '-50% en 2ª ud.'       -> (None, '50% en la 2ª unidad')
    - '-10% o -15%'          -> (None, '10% o 15% (según cantidad)')
    """
    txt = (badge or "").strip()
    if not txt:
        return None, None
    m = re.search(r"-?(\d{1,2})\s*%", txt)
    pct = m.group(1) if m else None

    bajo = txt.lower()
    if any(x in bajo for x in ("novedad", "súper precio", "super precio",
                               "nuevo", "destacado")):
        return None, None
    if "2ª" in bajo or "2a " in bajo or "segunda" in bajo:
        return None, f"{pct}% en la 2ª unidad"
    if "2x" in bajo or "3x" in bajo:
        return None, f"pack {txt.replace('-', '').strip()}"
    if "pack" in bajo:
        return None, "pack ahorro"
    if re.search(r"o\s*-?\d{1,2}\s*%", bajo):
        return None, txt.replace("-", "").strip()
    if pct:
        return int(pct), None
    return None, txt


def buscar_iskaypet(cfg_tienda, q):
    """Tiendas Iskaypet (Tiendanimal, Kiwoko): leen sus páginas de ofertas.
    El buscador de estas tiendas funciona con JavaScript, así que no sirve
    para consultar desde aquí; se usan las páginas /ofertas y /promociones.
    Las palabras clave se aplican después, sobre el título."""
    from bs4 import BeautifulSoup
    nombre = cfg_tienda.get("nombre", "iskaypet")
    deals, errs = [], []
    paginas = cfg_tienda.get("paginas") or []
    for url in paginas:
        try:
            r = fetch(url)
        except Exception as e:
            errs.append(f"{url}: {type(e).__name__}")
            continue
        if r.status_code != 200:
            errs.append(f"{url}: HTTP {r.status_code}")
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select(".isk-product-card"):
            titulo = card.get("data-product-name")
            url_p = card.get("data-url")
            precio = None
            price_el = card.select_one("[data-min-price]")
            if price_el:
                precio = to_float(price_el.get("data-min-price"))
            if precio is None:
                price_el = card.select_one(".isk-product-card__price")
                precio = to_float(price_el.get_text()) if price_el else None
            desc, promo = None, None
            badge = card.select_one(".isk-badge[data-label-content]")
            if badge:
                desc, promo = _analizar_badge(badge.get("data-label-content", ""))
            if titulo and url_p and precio:
                ant = round(precio / (1 - desc / 100), 2) if desc else None
                img_el = card.select_one("img[src]")
                imagen = img_el.get("src") if img_el else None
                d = make_deal(nombre, titulo, url_p, precio, ant, desc,
                              imagen=imagen)
                if d:
                    vars_ = variantes_iskaypet(url_p)
                    if len(vars_) > 1:
                        d["variantes"] = vars_[:8]
                    if promo:
                        d["promo"] = promo
                        m_pct = re.search(r"(\d{1,2})", promo)
                        elegida = None
                        for v in variantes_iskaypet(url_p):
                            txt = (v.get("promo") or "").lower()
                            if m_pct and m_pct.group(1) in txt and "2" in txt:
                                elegida = v
                                break
                        if elegida:
                            d["precio"] = elegida["precio"]
                            d["formato"] = elegida["formato"]
                        else:
                            tam = variante_iskaypet(url_p, precio)
                            if tam:
                                d["formato"] = tam
                    elif desc:
                        # precio habitual real desde la ficha del producto
                        real_ant, real_final = precio_habitual_iskaypet(url_p)
                        if real_ant and real_final and \
                                abs(real_final - precio) / max(precio, 1) < 0.02:
                            d["precio_anterior"] = real_ant
                            d["descuento"] = round((1 - precio / real_ant) * 100)
                            d["precio_anterior_real"] = True
                        else:
                            # sin precio de referencia real: no vale para Chollometro
                            d["anterior_estimado"] = True
                    deals.append(d)
    return deals, ("; ".join(errs) if errs else None)


ADAPTADORES = {
    "amazon": buscar_amazon,
    "mediamarkt": buscar_mediamarkt,
    "jsonld": buscar_jsonld,
    "woo": buscar_woo,
    "pccomponentes": buscar_pccomponentes,
    "iskaypet": buscar_iskaypet,
    "aliexpress": buscar_aliexpress,
}

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tienda", default="", help="rastrear solo esta tienda")
    args = ap.parse_args()

    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    filtros = cfg["filtros"]
    seen = set(load_json(SEEN, []))
    pending = load_json(PENDING, [])

    nuevos = []
    errores = []
    firmas = set()

    def firma(d):
        """Evita duplicados del mismo producto hallados por varias palabras clave."""
        return (d["tienda"], normaliza(d["titulo"])[:60], d["precio"])

    for cat_name, cat in cfg["categorias"].items():
        for tienda_name in cat["tiendas"]:
            if args.tienda and tienda_name != args.tienda:
                continue
            tcfg = cfg["tiendas"].get(tienda_name)
            if not tcfg:
                errores.append(f"{cat_name}/{tienda_name}: tienda no definida")
                continue
            adapt = ADAPTADORES.get(tcfg["tipo"])
            if not adapt:
                errores.append(f"{cat_name}/{tienda_name}: tipo '{tcfg['tipo']}' sin adaptador")
                continue
            # Las tiendas tipo "página" (Iskaypet) se leen una sola vez y se
            # filtran por título; las demás buscan una vez por palabra clave.
            consultas = [""] if tcfg["tipo"] == "iskaypet" else cat["palabras_clave"]
            limite = tcfg.get("limite_consultas")
            if limite:
                consultas = consultas[:int(limite)]
            for kw in consultas:
                try:
                    deals, err = adapt(tcfg, kw)
                except Exception as e:
                    errores.append(f"{cat_name}/{tienda_name}/{kw or '-'}: {type(e).__name__}: {e}")
                    continue
                if err:
                    errores.append(f"{cat_name}/{tienda_name}/{kw or '-'}: {err}")
                for d in deals:
                    d["categoria"] = cat_name
                    d["canal"] = cat.get("canal")
                    if kw:
                        d["palabra_clave"] = kw
                    else:
                        kw_match = coincide(d["titulo"], cat["palabras_clave"])
                        if not kw_match:
                            continue
                        d["palabra_clave"] = kw_match
                    # filtros
                    if d["id"] in seen or any(p["id"] == d["id"] for p in pending):
                        continue
                    if filtros.get("precio_maximo") and d["precio"] > filtros["precio_maximo"]:
                        continue
                    if filtros.get("precio_minimo") and d["precio"] < filtros["precio_minimo"]:
                        continue
                    vetadas = filtros.get("palabras_vetadas") or []
                    if any(normaliza(v) in normaliza(d["titulo"]) for v in vetadas):
                        continue
                    if filtros.get("solo_espanol", True) and es_ingles(d["titulo"]):
                        continue
                    desc = d.get("descuento")
                    if desc is not None and desc < filtros["descuento_minimo"]:
                        continue
                    dmax = filtros.get("descuento_maximo")
                    if dmax and desc is not None and desc > dmax:
                        continue
                    if desc is None and not filtros.get("avisar_si_no_hay_descuento"):
                        continue
                    f = firma(d)
                    if f in firmas:
                        continue
                    firmas.add(f)
                    # histórico de precios: ¿es mínimo histórico?
                    try:
                        import db
                        minimo_previo, es_minimo = db.registrar_precio(d)
                        d["precio_minimo"] = minimo_previo
                        d["minimo_historico"] = es_minimo
                    except Exception:
                        pass
                    seen.add(d["id"])
                    nuevos.append(d)
                time.sleep(float(tcfg.get("pausa", 0.3)))  # cortesía con la tienda

    if args.dry_run:
        for d in nuevos:
            print(f"[{d['categoria']}] {d['tienda']} | {d['titulo'][:70]} | "
                  f"{d['precio']}€ dto={d.get('descuento')}%")
        print(f"\n{len(nuevos)} ofertas nuevas (dry-run, no guardadas)")
        if errores:
            print("\n-- avisos --")
            for e in errores[:15]:
                print(" ", e)
        return

    pending.extend(nuevos)
    save_json(PENDING, pending)
    save_json(SEEN, sorted(seen))
    print(f"✅ {len(nuevos)} ofertas nuevas -> data/pending.json (total: {len(pending)})")
    if errores:
        print(f"\n⚠️ {len(errores)} avisos:")
        for e in errores[:15]:
            print(" ", e)


if __name__ == "__main__":
    sys.exit(main())
