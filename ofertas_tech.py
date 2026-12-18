# -*- coding: utf-8 -*-
"""
Busca ofertas reales de tecnología en las tiendas que seguimos
(MediaMarkt, PcComponentes, GAME, Miravia, AliExpress, El Corte Inglés,
Carrefour, Amazon, Fnac) y las verifica antes de proponerlas.

Catálogo: videojuegos y consolas, portátiles, móviles, tablets, monitores,
televisores, aspiradoras y audio.

Flujo:
  1. precioreal: categorías de videojuegos/gaming, con % de bajada.
  2. descarta lo que ya está en Chollometro y lo que baja poco.
  3. abre la ficha de precioreal y se queda con la oferta más barata de una
     tienda de confianza.
  4. resuelve el enlace real de la tienda con el navegador y comprueba el
     precio en la ficha (JSON-LD o campo propio).
  5. `revisar`: duplicado en Chollometro + ¿es buena oferta?

Uso:
    python ofertas_tech.py                 # lista candidatos
    python ofertas_tech.py --proponer      # propone el mejor
    python ofertas_tech.py --min 12 --paginas 3
"""
import argparse
import json
import re
import unicodedata
from datetime import datetime

from bs4 import BeautifulSoup

import finder
import precioreal
import revisar
import tiendas


def _norm_txt(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s


def _titulo_coincide(nombre, titulo_tienda):
    """¿La ficha de la tienda es de este producto? Compara palabras y códigos
    compactos (p. ej. 'C805' dentro de '75C805', 'A65' dentro de 'K55A65PB')."""
    a = {w for w in re.findall(r"[a-z0-9]{3,}", _norm_txt(nombre))}
    b = {w for w in re.findall(r"[a-z0-9]{3,}", _norm_txt(titulo_tienda))}
    comunes = a & b
    if len(comunes) >= 2:
        return True
    if comunes:
        ca = "".join(re.findall(r"[a-z0-9]+", _norm_txt(nombre)))
        cb = "".join(re.findall(r"[a-z0-9]+", _norm_txt(titulo_tienda)))
        if any(len(w) >= 3 and w in cb for w in a):
            return True
        if any(len(w) >= 4 and w in ca for w in b):
            return True
    return False


def _pulgadas(texto):
    """Tamaño en pulgadas si aparece como 50'', 50\" o 'pulgadas' (no 6,73\")."""
    m = re.search(r"""(?<![\d.,])(\d{2,3})\s*(?:''|"|”|″|pulgadas|pulg\.?)""",
                  texto or "", re.I)
    return int(m.group(1)) if m else None


def _pulgadas_ficha(url):
    """Pulgadas que indica la URL de la ficha de precioreal (variante o modelo)."""
    s = (url or "").lower()
    m = re.search(r"/(\d{2,3})-pulgadas(?:[/?#]|$)", s)
    if m:
        return int(m.group(1))
    m = re.search(r"(?:kd|ke|xr|tx|un|qn|bravia)[-_]?(\d{2,3})[a-z]", s)
    return int(m.group(1)) if m else None


def _condicion_usada(html):
    """Devuelve UsedCondition/RefurbishedCondition si la ficha de la tienda es
    de segunda mano o reacondicionada (p. ej. Fnac 2ª Vida)."""
    try:
        soup = BeautifulSoup(html or "", "html.parser")
        for b in soup.find_all("script", type="application/ld+json"):
            try:
                d = json.loads(b.string or "")
            except Exception:
                continue
            for it in (d if isinstance(d, list) else [d]):
                if not isinstance(it, dict) or it.get("@type") != "Product":
                    continue
                offs = it.get("offers") or []
                if isinstance(offs, dict):
                    offs = [offs]
                for of in offs:
                    c = str(of.get("itemCondition") or "")
                    for malo in ("UsedCondition", "RefurbishedCondition",
                                 "DamagedCondition"):
                        if malo in c:
                            return malo
    except Exception:
        pass
    return None


def _motivo_descarte(html):
    """Reacondicionado, usado, outlet o pocas unidades: no proponer."""
    cond = _condicion_usada(html)
    if cond:
        return f"la tienda lo vende como reacondicionado/2ª Vida ({cond}): no es nuevo"
    html = html or ""
    m = re.search(r'"availability"\s*:\s*"([^"]+)"', html)
    if m and re.search(r"OutOfStock|SoldOut|Discontinued|LimitedAvailability", m.group(1)):
        return f"disponibilidad {m.group(1).rsplit('/', 1)[-1]}"
    try:
        soup = BeautifulSoup(html, "html.parser")
        for s in soup.find_all(["script", "style", "noscript"]):
            s.decompose()
        texto = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).lower()
    except Exception:
        texto = ""
    malos = [
        (r"estado\s*:\s*(?:reacondicionado|renovado|usado|de\s+segunda\s+mano|de\s+exposici[oó]n)",
         "reacondicionado/usado"),
        (r"producto\s+(?:reacondicionado|renovado|usado|de\s+exposici[oó]n|de\s+segunda\s+mano)",
         "reacondicionado/usado"),
        (r"art[ií]culo\s+(?:reacondicionado|usado|de\s+exposici[oó]n|de\s+segunda\s+mano)",
         "reacondicionado/usado"),
        (r"(?:producto|art[ií]culo)\s+de\s+outlet", "outlet"),
        (r"últimas?\s+unidades?", "últimas unidades"),
        (r"última\s+unidad", "última unidad"),
        (r"s[oó]lo\s+quedan?\s+\d+", "pocas unidades"),
        (r"quedan?\s+(?:solo\s+|s[oó]lo\s+)?\d+\s+unidades?", "pocas unidades"),
        (r"pocas\s+unidades", "pocas unidades"),
        (r"menos\s+de\s+\d+\s+unidades", "pocas unidades"),
        (r"stock\s+limitado", "stock limitado"),
    ]
    for pat, motivo in malos:
        if re.search(pat, texto):
            return f"descarte por {motivo}"
    return None


CATEGORIAS = [
    # gaming
    "videojuegos",
    "juegos-de-nintendo-switch",
    "juegos-ps5",
    "juegos-ps4",
    "juegos-xbox",
    "mandos",
    "accesorios-gaming",
    "accesorios-gaming-para-pc",
    "consolas",
    "consolas-portatiles",
    "accesorios-playstation",
    "accesorios-para-nintendo",
    # informática
    "portatiles",
    "portatiles-para-gamers",
    "portatil-2-en-1-tactil",
    "tablets",
    "monitores",
    # telefonía y hogar
    "moviles-y-smartphones",
    "smartwatches",
    "tv-y-televisores",
    "proyectores",
    "aspiradoras",
    "audio-y-hi-fi",
    "altavoces",
    "routers",
    # componentes y escritorio
    "ssd",
    "tarjetas-graficas",
    "impresoras",
    "sillas-gaming",
    # hogar
    "cafeteras",
    "colchones",
    # ocio, bebidas y hogar
    "juegos-y-juegos-de-mesa",
    "juguetes",
    "bebidas",
    "refrescos",
    "cafe",
    "panales",
    "cuidado-infantil-y-bebe",
    "toallitas-humedas-para-bebe",
    "supermercado-y-alimentacion",
]

MIN_PCT = 12
MAX_EVALUAR = 12
PRECIO_MIN = 5
PRECIO_MAX = 2500
PAGINA_MAX = 24


def parsear_categoria(url):
    """Productos de una página de categoría de precioreal."""
    r = finder.fetch(url, timeout=30)
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for art in soup.select("article.sf-product-card"):
        a = art.select_one("a.sf-card-main[href]")
        if not a:
            continue
        texto = re.sub(r"\s+", " ", art.get_text(" ", strip=True))
        m = re.search(r"(\d+)\s*%\s*por debajo de lo habitual", texto, re.I)
        fuerte = art.select_one("[data-card-price] strong")
        out.append({
            "nombre": art.get("data-name") or (art.select_one("h2").get_text(" ", strip=True)
                                               if art.select_one("h2") else ""),
            "url": "https://www.precioreal.com" + a["href"],
            "precio": finder.to_float(fuerte.get_text()) if fuerte else None,
            "pct": int(m.group(1)) if m else None,
            "en_chollometro": "en chollometro" in texto.lower(),
        })
    return out


def descubrir(min_pct=MIN_PCT, paginas=2, desde=1):
    """Productos de las categorías, empezando en la página `desde`."""
    vistos, cands = set(), []
    for cat in CATEGORIAS:
        for pag in range(desde, desde + paginas):
            url = f"https://www.precioreal.com/comparador/categorias/{cat}"
            if pag > 1:
                url += f"?pagina={pag}"
            try:
                prods = parsear_categoria(url)
            except Exception:
                continue
            for p in prods:
                if p["url"] in vistos or not p["precio"]:
                    continue
                vistos.add(p["url"])
                # la marca "En Chollometro" de precioreal NO descarta aquí:
                # puede ser una oferta activa antigua o de otra variante.
                # Quien decide es el control de duplicados (regla de 1 mes).
                if (p["pct"] or 0) < min_pct:
                    continue
                if not (PRECIO_MIN <= p["precio"] <= PRECIO_MAX):
                    continue
                p["categoria"] = cat
                cands.append(p)
    cands.sort(key=lambda p: -(p["pct"] or 0))
    return cands


def mejor_oferta(ficha):
    """Oferta nueva, de tienda de confianza, al mejor precio."""
    validas = ofertas_validas(ficha)
    return validas[0] if validas else None


def ofertas_validas(ficha):
    """Ofertas de la ficha que merece la pena verificar, de más barata a más cara."""
    # en AliExpress y Miravia todo es marketplace: no se puede descartar por eso
    marketplace_ok = {"aliexpress", "miravia"}
    validas = [o for o in ficha["ofertas"]
               if o["condicion"] == "new"
               and (not o["marketplace"] or o["tienda"] in marketplace_ok)
               and o["tienda"] in tiendas.TIENDAS
               and o["salida"]
               and o["stock"] != "out"]
    return validas


def _validar_oferta(cand, of):
    """Abre la tienda de esta oferta y devuelve dict con el resultado."""
    try:
        final, html = tiendas.resolver(of["salida"])
    except Exception as e:
        return {"error": f"abrir tienda: {type(e).__name__}", **cand}

    final = tiendas.limpiar(final)
    precio = tiendas.precio_html(final, html)
    anterior = tiendas.precio_anterior(final, html)

    # producto NUEVO y con stock normal: fuera reacondicionados/2ª Vida,
    # outlet, segunda mano, últimas unidades o stock limitado
    motivo_descarte = _motivo_descarte(html)
    if motivo_descarte:
        return {"error": motivo_descarte, **cand}

    # el título de la ficha debe corresponder al producto (evita páginas raras)
    try:
        titulo_tienda = tiendas.titulo_producto(html) or ""
    except Exception:
        titulo_tienda = ""
    pulg_tienda = _pulgadas(titulo_tienda)
    pulg_ficha = _pulgadas_ficha(cand["url"])
    if pulg_ficha and pulg_tienda and pulg_ficha != pulg_tienda:
        return {"error": f"variante distinta: ficha {pulg_ficha}\" "
                         f"vs tienda {pulg_tienda}\"", **cand}
    if titulo_tienda and not _titulo_coincide(cand["nombre"], titulo_tienda):
        return {"error": f"título de tienda no coincide: {titulo_tienda[:45]}",
                **cand}

    # el precio de la tienda puede ser igual o MEJOR que el de precioreal;
    # si es peor (subió) o sospechosamente mucho menor (otra variante), fuera
    if not precio:
        return {"error": "sin precio en la ficha de la tienda", **cand}
    if precio > of["precio"] + max(0.5, of["precio"] * 0.03):
        return {"error": f"la tienda marca más que precioreal "
                         f"({precio:.2f} € vs {of['precio']:.2f} €)", **cand}
    if precio < of["precio"] * 0.55:
        return {"error": f"precio de tienda demasiado bajo "
                         f"({precio:.2f} € vs {of['precio']:.2f} €): ¿otra variante?",
                **cand}

    # AliExpress: solo si el envío sale de España
    if of["tienda"] == "aliexpress":
        texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).lower()
        if not re.search(r"env[ií]o desde (espa|esp[a-z]*)|enviado desde (espa|esp)"
                         r"|almac[eé]n (de )?espa|spain warehouse", texto):
            return {"error": "AliExpress sin envío desde España confirmado", **cand}

    # el nombre de precioreal a veces omite la plataforma ("Undisputed");
    # solo se amplía con el de la tienda si el candidato NO trae ya plataforma
    # (si no, "Mario Wonder - Nintendo Switch" pasaría a "...Switch 2 Edition")
    nombre = cand["nombre"]
    trae_plataforma = any(x in nombre.lower() for x in
                          ("switch", "ps5", "ps4", "playstation", "xbox", "nintendo"))
    if (not trae_plataforma and titulo_tienda
            and nombre.lower() in titulo_tienda.lower()
            and len(titulo_tienda) <= len(nombre) + 45):
        nombre = titulo_tienda

    # añadir las pulgadas al título si la tienda las da y el nombre no las trae
    if pulg_tienda and _pulgadas(nombre) is None:
        nombre = f'{nombre} {pulg_tienda}"'

    return {
        **cand,
        "nombre": nombre,
        "tienda": of["tienda"],
        "tienda_precio": precio,
        "tienda_anterior": anterior,
        "envio_gratis": of["envio_gratis"],
        "url_tienda": final,
        "ficha": cand["url"],
        "imagen": tiendas.imagen_de(html, final),
    }


def evaluar(cand):
    """Verifica un candidato en la tienda. Prueba las ofertas de la ficha de
    más barata a más cara hasta que una se confirme en la tienda real."""
    try:
        ficha = precioreal.ficha(cand["url"])
    except Exception as e:
        return {"error": f"ficha precioreal: {type(e).__name__}", **cand}

    validas = ofertas_validas(ficha)
    if not validas:
        return None

    ultimo = None
    for of in validas[:4]:
        res = _validar_oferta(cand, of)
        if not res.get("error"):
            return res
        ultimo = res
    return ultimo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proponer", action="store_true")
    ap.add_argument("--min", type=int, default=MIN_PCT)
    ap.add_argument("--paginas", type=int, default=2)
    ap.add_argument("--max", type=int, default=MAX_EVALUAR)
    args = ap.parse_args()

    cands = descubrir(args.min, args.paginas)
    print(f"{len(cands)} candidatos con >={args.min}% (sin estar en Chollometro)\n")

    validos = []
    for cand in cands[:args.max]:
        res = evaluar(cand)
        if not res:
            continue
        if res.get("error"):
            print(f"  ✗ {cand['nombre'][:45]:<45} {res['error'][:60]}")
            continue
        print(f"  ✓ {res['tienda']:<12} {res['tienda_precio']:>7.2f} € "
              f"(-{res['pct']}%) {res['nombre'][:50]}")
        validos.append(res)

    print(f"\nverificados en tienda: {len(validos)}")
    if not args.proponer or not validos:
        for v in validos:
            print(f"-{v['pct']}% {v['tienda_precio']:.2f} € {v['tienda']:<12} "
                  f"{v['nombre'][:55]}")
            print("   ", v["url_tienda"][:110])
        return

    for v in validos:
        chk = revisar.revisar(v["nombre"], v["url_tienda"], v["tienda_precio"],
                              v["tienda_anterior"], url_precioreal=v["ficha"],
                              categoria="gaming")
        print(f"\n== {v['nombre'][:55]} ({v['tienda']}) ==")
        print(("✅ " if chk["ok"] else "❌ ") + chk["texto"].replace("\n", " | "))
        if chk["ok"]:
            print("ELEGIDO:", v["tienda"], v["tienda_precio"], v["url_tienda"])
            return
    print("\nninguno pasó el control")


if __name__ == "__main__":
    main()
