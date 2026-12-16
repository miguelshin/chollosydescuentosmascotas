# -*- coding: utf-8 -*-
"""
PrecioReal (precioreal.com): comparador con histórico de precios.

Se usa para una sola cosa: decidir si una oferta es BUENA o si es el precio
habitual disfrazado. Datos que da la ficha:
  - precio de hoy (mejor tienda nueva)
  - habitual de los últimos 90 días (mediana)
  - mínimo de 2 años y cuándo fue
  - máximo de 2 años
  - en cuántos de los últimos 90 días estuvo más barato que hoy
  - si ya está publicado en Chollometro

Regla de "buena oferta" (explícita, para no autoengañarnos):
  * al menos un 15% por debajo del habitual de 90 días, o
  * al menos un 10% por debajo y entre los 3 días más baratos de los últimos 90.
  Si está a precio habitual (menos de un 10% de bajada), no se propone.
"""
import re
from datetime import datetime

from bs4 import BeautifulSoup

import finder

BASE = "https://www.precioreal.com"
DTO_MINIMO = 12      # % por debajo del habitual para considerarla buena
DTO_MINIMO_TOP = 10  # % si además está entre los días más baratos
DIAS_TOP = 3
DIAS_FRECUENTE = 20  # si fue más barato en tantos días de 90, no es chollo
DIAS_RECIENTE = 30   # si el mínimo fue tan reciente, no es chollo
MARGEN_MINIMO = 1.04  # no proponer si está >4% por encima de su mínimo de 2 años
_CACHE = {}

MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
         "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10,
         "noviembre": 11, "diciembre": 12}


def _dias_desde(texto):
    """'6 de diciembre de 2026' -> días transcurridos desde hoy."""
    m = re.search(r"(\d{1,2}) de (\w+) de (\d{4})", texto or "")
    if not m:
        return None
    mes = MESES.get(m.group(2).lower())
    if not mes:
        return None
    try:
        fecha = datetime(int(m.group(3)), mes, int(m.group(1)))
    except ValueError:
        return None
    return (datetime.now() - fecha).days


def _soup(url):
    if url in _CACHE:
        return _CACHE[url]
    r = finder.fetch(url, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"precioreal {r.status_code} en {url}")
    soup = BeautifulSoup(r.text, "html.parser")
    _CACHE[url] = soup
    return soup


def _texto(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el else ""


def _euros(texto):
    return [finder.to_float(x) for x in re.findall(r"\d+[.,]\d{2}\s*€", texto or "")]


def buscar(q, limite=8):
    """Productos de precioreal que coinciden con la búsqueda."""
    url = f"{BASE}/comparador/catalogo?q={finder.requests.utils.quote(q)}"
    soup = _soup(url)
    out = []
    for art in soup.select("article"):
        a = art.select_one("a[href*='/comparador/productos/']")
        if not a:
            continue
        texto = _texto(art)
        precios = [p for p in _euros(texto) if p]
        nombre = _texto(art.select_one("h2, h3, [class*='title']"))[:120] or texto[:80]
        out.append({
            "nombre": nombre,
            "url": BASE + a["href"],
            "precio": min(precios) if precios else None,
            "en_chollometro": "en chollometro" in texto.lower(),
            "texto": texto[:400],
        })
        if len(out) >= limite:
            break
    return out


def ficha(url):
    """Datos de precio e histórico de una ficha de precioreal."""
    soup = _soup(url)
    full = _texto(soup)

    ofertas = []
    for el in soup.select("[data-shop]"):
        try:
            precio = float(el.get("data-price"))
        except (TypeError, ValueError):
            continue
        t = _texto(el)
        salida = el.select_one('a[href*="/comparador/salir/"]')
        ofertas.append({
            "tienda": el.get("data-shop"),
            "condicion": el.get("data-condition") or "new",
            "precio": precio,
            "envio_gratis": el.get("data-free") == "1",
            "stock": el.get("data-stock"),
            "marketplace": "vendido por marketplace" in t.lower(),
            "en_chollometro": "en chollometro" in t.lower(),
            "salida": salida.get("href") if salida else None,
        })
    ofertas.sort(key=lambda o: o["precio"])
    nuevas = [o for o in ofertas if o["condicion"] == "new" and not o["marketplace"]]

    def num(patron):
        m = re.search(patron, full, re.I)
        return finder.to_float(m.group(1)) if m else None

    habitual = num(r"Habitual 90 d[íi]as\s*([\d.,]+)\s*€")
    minimo = num(r"M[íi]nimo 2 a[ñn]os\s*([\d.,]+)\s*€")
    maximo = num(r"M[áa]ximo 2 a[ñn]os\s*([\d.,]+)\s*€")
    pct = None
    m = re.search(r"(\d+)\s*%\s*por debajo de (?:lo habitual|su precio habitual)", full, re.I)
    if m:
        pct = int(m.group(1))

    dias = None
    m = re.search(r"El precio fue inferior al de hoy en (\d+) de los (\d+) d[íi]as", full, re.I)
    if m:
        dias = int(m.group(1))

    fecha_min = None
    m = re.search(r"M[íi]nimo 2 a[ñn]os\s*[\d.,]+\s*€\s*(\d{1,2} de \w+ de \d{4})", full)
    if m:
        fecha_min = m.group(1)

    historial = []
    for tr in soup.select("tr"):
        celdas = [_texto(td) for td in tr.select("td")]
        if len(celdas) >= 2:
            p = finder.to_float(celdas[1])
            if p:
                historial.append((celdas[0], p))

    return {
        "url": url,
        "ofertas": ofertas,
        "mejor_nueva": nuevas[0] if nuevas else None,
        "habitual_90d": habitual,
        "minimo_2a": minimo,
        "fecha_minimo": fecha_min,
        "maximo_2a": maximo,
        "pct_bajo_habitual": pct,
        "dias_mas_barato": dias,
        "historial": historial,
        # solo cuenta si la mejor oferta nueva ya está publicada en Chollometro
        "en_chollometro": bool(nuevas and nuevas[0]["en_chollometro"]),
    }


def veredicto(url, precio, tienda=None, relajar_reciente=False):
    """
    ¿Es buena oferta? Devuelve dict con:
      buena   -> bool
      motivos -> list[str] (por qué no es buena)
      notas   -> list[str] (contexto honesto)
    """
    f = ficha(url)
    habitual, minimo, dias = f["habitual_90d"], f["minimo_2a"], f["dias_mas_barato"]
    pct = f["pct_bajo_habitual"]

    if pct is None and habitual:
        pct = round((1 - precio / habitual) * 100)

    res = {
        "buena": True,
        "motivos": [],
        "notas": [],
        "habitual_90d": habitual,
        "minimo_2a": minimo,
        "fecha_minimo": f["fecha_minimo"],
        "maximo_2a": f["maximo_2a"],
        "pct_bajo_habitual": pct,
        "dias_mas_barato": dias,
        "mejor_nueva": f["mejor_nueva"],
        "en_chollometro": f["en_chollometro"],
        "ofertas": f["ofertas"],
    }

    def no(msg):
        res["buena"] = False
        res["motivos"].append(msg)

    def nota(msg):
        res["notas"].append(msg)

    # --- ¿es el precio habitual? ---
    if habitual:
        if precio >= habitual * 0.97:
            no(f"está a precio habitual ({precio:.2f} € frente a un habitual "
               f"de {habitual:.2f} €): no hay oferta real")
        elif (pct or 0) < DTO_MINIMO and not (
                dias is not None and dias <= DIAS_TOP and (pct or 0) >= DTO_MINIMO_TOP):
            no(f"solo baja un {pct}% respecto al habitual ({habitual:.2f} €)")

    # --- ¿ha estado más barato hace poco? ---
    if dias is not None:
        if dias >= DIAS_FRECUENTE:
            no(f"fue más barato en {dias} de los últimos 90 días: el precio "
               f"actual no es nada especial")
        elif dias > DIAS_TOP:
            nota(f"solo {dias} de los últimos 90 días estuvo más barato")
        else:
            nota("está entre los precios más bajos de los últimos 90 días")

    # --- mínimo de 2 años ---
    if minimo and minimo < precio * 0.99:
        reciente = _dias_desde(f["fecha_minimo"])
        if reciente is not None and reciente <= DIAS_RECIENTE:
            no(f"hace {reciente} días costó {minimo:.2f} €"
               + (f" ({f['fecha_minimo']})" if f["fecha_minimo"] else ""))
        elif precio > minimo * MARGEN_MINIMO:
            pct_sobre = round((precio / minimo - 1) * 100)
            no(f"está un {pct_sobre}% por encima de su mínimo de 2 años "
               f"({minimo:.2f} €" +
               (f", {f['fecha_minimo']}" if f["fecha_minimo"] else "") + ")")
        else:
            nota(f"cerca de su mínimo de 2 años ({minimo:.2f} €"
                 + (f", {f['fecha_minimo']}" if f["fecha_minimo"] else "") + ")")

    # --- ¿es un "mínimo" que en realidad es su precio habitual? ---
    # Si hace poco (≤30 días) ya estuvo a un precio casi igual (≤6% más),
    # los moderadores lo rechazan como "es su precio habitual" aunque hoy
    # figure como mínimo de 2 años. Ej.: Lenovo IdeaPad Flex 5 14ABR8 a
    # 559,93 €, que ya estaba a 559,93 € el día anterior y a 577,69 € hacía 8 días.
    recent = []
    for fecha_txt, p_hist in (f.get("historial") or []):
        d = _dias_desde(fecha_txt)
        if d is None or d <= 0:
            continue
        if d <= DIAS_RECIENTE and p_hist <= precio * 1.06:
            recent.append((d, p_hist))
    if recent:
        recent.sort()
        d, p_hist = recent[0]
        cuando = "ayer" if d == 1 else f"hace {d} días"
        msg = (f"ya costó {p_hist:.2f} € {cuando} según el histórico reciente: "
               f"no es una bajada nueva")
        if relajar_reciente:
            nota(msg + " · pero no está activa en Chollometro desde hace más de una semana")
        else:
            no(msg)

    # --- coherencia con la tienda concreta ---
    if tienda:
        iguales = [o for o in f["ofertas"]
                   if o["tienda"] == tienda.lower() and o["condicion"] == "new"]
        if iguales and abs(iguales[0]["precio"] - precio) > max(0.5, precio * 0.05):
            no(f"precioreal da {iguales[0]['precio']:.2f} € en {tienda}, "
               f"no {precio:.2f} € (¿otra variante o precio caducado?)")

    # --- más barato que cualquier tienda seguida = dato sospechoso ---
    mejor = f["mejor_nueva"]
    if mejor and precio < mejor["precio"] * 0.95 and not tienda:
        no(f"más barato que la mejor tienda seguida ({mejor['precio']:.2f} € en "
           f"{mejor['tienda']}): comprobar variante antes de publicar")

    return res


def formatear(v, precio=None):
    """Resumen legible para la propuesta."""
    lineas = []
    if v.get("habitual_90d"):
        lineas.append(f"Precio habitual (90 días): {v['habitual_90d']:.2f} €")
    if v.get("pct_bajo_habitual") is not None:
        lineas.append(f"Bajada real: {v['pct_bajo_habitual']}%")
    if v.get("minimo_2a"):
        txt = f"Mínimo 2 años: {v['minimo_2a']:.2f} €"
        if v.get("fecha_minimo"):
            txt += f" ({v['fecha_minimo']})"
        lineas.append(txt)
    if v.get("dias_mas_barato") is not None:
        lineas.append(f"Días más baratos en 90 días: {v['dias_mas_barato']}")
    if v.get("en_chollometro"):
        lineas.append("⚠️ Ya aparece en Chollometro")
    for m in v.get("motivos") or []:
        lineas.append("❌ " + m)
    for n in v.get("notas") or []:
        lineas.append("• " + n)
    return "\n".join(lineas)


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "donkey kong bananza"
    for p in buscar(q, limite=2):
        print(f"{p['precio']} € | {p['nombre'][:60]}")
        v = veredicto(p["url"], p["precio"] or 0)
        print("  " + formatear(v).replace("\n", "\n  "))
