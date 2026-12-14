# -*- coding: utf-8 -*-
"""
Acceso a las tiendas con el Chrome real (perfil con sesión).

El Corte Inglés y Carrefour bloquean las peticiones normales (403) y también
Chromium sin sesión. Se abren con el navegador del worker y se lee el precio
del JSON-LD de la ficha.

También resuelve los enlaces de salida de precioreal (token firmado que caduca
si se pide por HTTP, pero funciona navegando).
"""
import json
import re
from urllib.parse import urlparse, urlunparse

import finder
import puente

TIENDAS = {"mediamarkt", "pccomponentes", "game", "miravia", "aliexpress",
           "elcorteingles", "carrefour", "amazon", "fnac"}

# tiendas que exigen navegador real para leer la ficha
NAVEGADOR = {"elcorteingles", "carrefour"}


def abrir(url, espera_ms=3500, scroll=False, espera=120):
    """Abre una URL en el Chrome del worker y devuelve (url_final, html)."""
    r = puente.enviar("html_url", url=url, espera_ms=espera_ms,
                      scroll=scroll, espera=espera)
    if not r.get("ok"):
        raise RuntimeError(r.get("error") or "worker sin respuesta")
    d = r.get("data") or {}
    return d.get("url"), d.get("html") or ""


def resolver(salida, espera_ms=4000):
    """Sigue el redirect firmado de precioreal hasta la tienda."""
    if not salida:
        raise ValueError("sin enlace de salida")
    if salida.startswith("/"):
        salida = "https://www.precioreal.com" + salida
    return abrir(salida, espera_ms=espera_ms)


def limpiar(url):
    """Quita parámetros de seguimiento y afiliados: deja el enlace canónico."""
    if not url:
        return url
    p = urlparse(url)
    return urlunparse((p.scheme, p.netloc, p.path, "", "", ""))


def _jsonld_precio(html):
    for bloque in re.findall(
            r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
            html, re.S):
        try:
            d = json.loads(bloque)
        except Exception:
            continue
        for it in (d if isinstance(d, list) else [d]):
            if not isinstance(it, dict) or it.get("@type") != "Product":
                continue
            of = it.get("offers") or {}
            if isinstance(of, list):
                of = of[0] if of else {}
            precio = finder.to_float(of.get("price") or of.get("lowPrice"))
            if precio:
                return precio
    return None


def precio_html(url, html):
    """Precio real de la ficha, con las reglas propias de cada tienda."""
    texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or ""))

    # MediaMarkt: su JSON-LD trae el precio tachado
    if "mediamarkt." in (url or ""):
        izq = re.search(r'data-test="branded-price-whole-value"[^>]*>(\d+)',
                        html or "")
        der = re.search(r'data-test="branded-price-decimal-value"[^>]*>(\d+)',
                        html or "")
        if izq and der:
            return finder.to_float(f"{izq.group(1)}.{der.group(1)}")
        return None   # sin su bloque de precio no nos fiamos de otro importe

    p = _jsonld_precio(html)
    if p:
        return p

    m = re.search(r'itemprop="price"[^>]*content="([\d.,]+)"', html or "")
    if m:
        return finder.to_float(m.group(1))

    # último recurso: primer importe con céntimos del texto
    m = re.search(r"(\d+[.,]\d{2})\s*€", texto)
    return finder.to_float(m.group(1)) if m else None


def precio_anterior(url, html):
    """Precio tachado de la ficha, si la tienda lo muestra."""
    if "mediamarkt." in (url or ""):
        m = re.search(r'data-test="mms-strike-price-type-xop"[^>]*>\s*([\d.,]+)',
                      html or "")
        return finder.to_float(m.group(1)) if m else None
    m = re.search(r'"(?:listPrice|strikePrice|highPrice)"\s*:\s*"?([\d.,]+)',
                  html or "")
    return finder.to_float(m.group(1)) if m else None


def titulo_producto(html):
    """Nombre del producto tal y como lo titula la tienda (h1 u og:title)."""
    if not html:
        return None
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I)
    if not m:
        m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    if not m:
        m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    if not m:
        return None
    t = re.sub(r"<[^>]+>", " ", m.group(1))
    t = re.sub(r"\s+", " ", t).strip()
    # quitar sufijos tipo "| GAME" o "- MediaMarkt"
    t = re.split(r"\s+[|\-–]\s+(?:GAME|MediaMarkt|PcComponentes|Amazon|Miravia|"
                 r"Fnac|El Corte Inglés|Carrefour)\b.*$", t, flags=re.I)[0].strip()
    return t or None


def imagen_de(html, base_url=""):
    """Imagen por defecto del producto (og:image, JSON-LD o primera foto)."""
    if not html:
        return None
    candidatas = []

    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content="([^"]+)"[^>]+property="og:image"', html, re.I)
    if m:
        candidatas.append(m.group(1))

    for bloque in re.findall(
            r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
            html, re.S):
        try:
            d = json.loads(bloque)
        except Exception:
            continue
        for it in (d if isinstance(d, list) else [d]):
            if not isinstance(it, dict) or it.get("@type") != "Product":
                continue
            img = it.get("image")
            if isinstance(img, list):
                candidatas.extend(x for x in img if isinstance(x, str))
            elif isinstance(img, str):
                candidatas.append(img)

    m = re.search(r'<img[^>]+(?:class="[^"]*(?:product|main|gallery)[^"]*")[^>]+src="([^"]+)"',
                  html, re.I)
    if m:
        candidatas.append(m.group(1))

    for c in candidatas:
        if c.startswith("//"):
            return "https:" + c
        if c.startswith("/") and base_url:
            p = urlparse(base_url)
            return f"{p.scheme}://{p.netloc}{c}"
        if c.startswith("http"):
            return c
    return None


def descargar_imagen(url, destino):
    """Descarga la imagen a disco. Devuelve la ruta o None."""
    try:
        r = finder.fetch(url, timeout=30)
        if r.status_code != 200 or len(r.content) < 1500:
            return None
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(r.content)
        return destino
    except Exception:
        return None


def verificar(tienda, url):
    """
    Comprueba precio en la ficha de la tienda.
    Devuelve dict: url, precio, anterior, ok.
    """
    tienda = (tienda or "").lower()
    if tienda in NAVEGADOR or tienda == "mediamarkt":
        final, html = abrir(url, espera_ms=4000)
        final = limpiar(final or url)
        return {"url": final, "precio": precio_html(final, html),
                "anterior": precio_anterior(final, html)}
    precio, anterior = finder.precio_actual(url)
    return {"url": limpiar(url), "precio": precio, "anterior": anterior}
