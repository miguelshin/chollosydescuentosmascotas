# -*- coding: utf-8 -*-
"""
Propone una oferta por Telegram con botones para publicarla en Chollometro.

Toda propuesta pasa por `revisar.revisar()`, que responde a dos preguntas:
  1. ¿Ya está publicada en Chollometro?
  2. ¿Es una buena oferta de verdad (precioreal) o es el precio habitual?

Modos:
  python proponer.py
      elige la mejor oferta de mascotas pendiente en data/pending.json

  python proponer.py --titulo "..." --url "..." --precio 30.50 [--anterior 39.99]
      propone una oferta concreta (gaming, tecnología...) tras pasar el control
"""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

import requests
import yaml

import chollometro
import revisar

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
PROPUESTA = BASE / "data" / "propuesta.json"
ENVIADAS = BASE / "data" / "propuestas_enviadas.json"

TIENDAS_GAMING = {"mediamarkt", "pccomponentes", "game", "miravia", "aliexpress"}

NOMBRES = {
    "mediamarkt": "MediaMarkt",
    "pccomponentes": "PcComponentes",
    "game": "GAME",
    "miravia": "Miravia",
    "aliexpress": "AliExpress",
    "amazon": "Amazon",
    "kiwoko": "Kiwoko",
    "tiendanimal": "Tiendanimal",
    "zooplus": "Zooplus",
}


def nombre_tienda(t):
    t = (t or "").strip()
    return NOMBRES.get(t.lower(), t.capitalize())


def cargar_cfg():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = cfg["telegram"]
    return tg["bot_token"].strip(), str(tg["chat_id"]).strip()


def _notas(chk):
    return "\n".join(f"• {n}" for n in chk.get("notas") or [])


def texto_oferta(d):
    """Borrador completo (título, precios si aplican, enlace y descripción)."""
    import re

    formato = d.get("formato") or ""
    nombre = chollometro.limpiar(d["titulo"])

    if d.get("promo"):
        pct = re.search(r"(\d{1,2})\s*%", d["promo"])
        pct = int(pct.group(1)) if pct else 20
        unidad = d["precio"]
        par = round(unidad + unidad * (1 - pct / 100), 2)
        antes = round(unidad * 2, 2)
        titulo = f"{nombre[:70]} {formato} - {pct}% en la 2ª unidad".replace("  ", " ")
        desc = (f"En {d['tienda'].capitalize()}, la segunda unidad está al {pct}%.\n\n"
                f"• Cuentas claras: la unidad sale a {chollometro.eur(unidad)} € y dos se "
                f"quedan en {chollometro.eur(par)} € frente a {chollometro.eur(antes)} €.\n"
                "• Hay que añadir dos unidades al carrito para que se aplique.\n"
                f"• Formato: {formato or 'el indicado en la ficha'}.\n\n"
                "Precio comprobado hoy y puede variar.")
        return (f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
                f"PRECIO ACTUAL (2 uds.):\n{chollometro.eur(par)}\n\n"
                f"PRECIO HABITUAL (2 uds.):\n{chollometro.eur(antes)}\n\n"
                f"ENLACE:\n{d['url']}\n\n"
                f"DESCRIPCIÓN:\n{desc}\n\n"
                f"ℹ️ Los precios son de 2 unidades (la 2ª al {pct}%).")

    titulo = chollometro.titulo_chollo(d)
    return (f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
            f"PRECIO ACTUAL:\n{chollometro.eur(d['precio'])}\n\n"
            f"PRECIO HABITUAL:\n{chollometro.eur(d.get('precio_anterior') or 0)}\n\n"
            f"ENLACE:\n{d['url']}\n\n"
            f"DESCRIPCIÓN:\n{chollometro.descripcion(d)}")


def habitual_de(d, chk):
    """(precio habitual, ¿es el tachado de la tienda?)."""
    if d.get("precio_anterior"):
        return d["precio_anterior"], True
    return (chk.get("precioreal") or {}).get("habitual_90d"), False


def _es_digital(titulo):
    t = (titulo or "").lower()
    return any(x in t for x in ("game key", "código", "codigo", "descarga",
                                "digital", "code in"))


def _plataforma(titulo):
    t = (titulo or "").lower()
    if "switch 2" in t:
        return "Nintendo Switch 2"
    if "switch" in t:
        return "Nintendo Switch"
    if "ps5" in t or "playstation 5" in t:
        return "PS5"
    if "ps4" in t or "playstation 4" in t:
        return "PS4"
    if "xbox series" in t:
        return "Xbox Series"
    if "xbox one" in t:
        return "Xbox One"
    return None


def _gancho(titulo):
    """Primera frase de la descripción: qué es y por qué merece la pena."""
    t = (titulo or "").lower()
    plat = _plataforma(titulo)

    if "juego de mesa" in t or "juegos de mesa" in t:
        return "Juego de mesa para una tarde en buena compañía."
    if any(x in t for x in ("pañal", "panal", "dodot", "pampers", "huggies")):
        return "Pañales del día a día, de los que más se gastan en casa."
    if "cerveza" in t:
        return "Cerveza para reponer la nevera a buen precio."
    if any(x in t for x in ("refresco", "coca-cola", "coca cola", "pepsi", "fanta",
                            "aquarius", "zumo")):
        return "Refrescos para tener la nevera llena sin gastar de más."
    if any(x in t for x in ("café", "cafe", "nespresso", "cápsulas", "capsulas")):
        return "Café para la cafetera a buen precio."

    if any(x in t for x in ("aspirador", "roborock", "roomba", "dreame")):
        if any(x in t for x in ("robot", "roborock", "roomba")):
            return ("Robot aspirador: se encarga de la limpieza él solo y te "
                    "ahorra tiempo todos los días.")
        return "Aspiradora cómoda y práctica para tener la casa limpia sin esfuerzo."

    if any(x in t for x in ("televisor", "smart tv", "bravia", "qled", "qned")) \
            or ("tcl" in t and "pulgada" in t):
        return ("Smart TV ideal para cine y series: buena imagen y todo el "
                "entretenimiento en un solo mando.")

    if any(x in t for x in ("portátil", "portatil", "notebook", "macbook",
                            "omnibook", "thinkpad", "ideapad")):
        if any(x in t for x in ("gaming", "rog", "legion", "omen", "predator",
                                "nitro", "victus", "tuf")):
            return "Portátil gaming con buena gráfica, listo para jugar y trabajar."
        return "Portátil versátil para estudiar, trabajar o ver series con soltura."

    if any(x in t for x in ("móvil", "movil", "5g", "smartphone", "iphone",
                            "galaxy", "pixel", "xiaomi", "redmi", "nubia",
                            "honor", "motorola", "oppo", "realme")):
        return "Móvil 5G para el día a día: buena pantalla y batería para llegar a todo."

    if "tablet" in t or "ipad" in t:
        return "Tablet cómoda para leer, ver series y trabajar."

    if "monitor" in t:
        return "Monitor con buena imagen, perfecto para trabajar o jugar."

    if any(x in t for x in ("auricular", "altavoz", "soundbar", "barra de sonido",
                            "cascos")):
        return "Buen sonido a precio rebajado."

    if any(x in t for x in ("mando", "cargador", "funda", "volante", "teclado",
                            "ratón", "webcam")):
        return (f"Accesorio para {plat}, perfecto para completar tu equipo." if plat
                else "Accesorio perfecto para completar tu equipo.")

    if "consola" in t:
        return "Consola de última generación, lo mejor para jugar a lo grande."

    if plat or "juego" in t or "edición" in t or "videojuego" in t:
        if "saturn tribute" in t:
            return ("Versión remasterizada de un clásico de Sega Saturn"
                    + (f" para {plat}." if plat else "."))
        if any(x in t for x in ("mario", "zelda", "pokémon", "pokemon", "kirby",
                                "donkey kong", "metroid", "splatoon", "luigi",
                                "animal crossing")):
            return "Exclusivo de Nintendo, de los que cuesta ver rebajados."
        if any(x in t for x in ("fifa", "ea sports fc", "madden", "nba",
                                "motogp", "moto go", "f1", "fórmula")):
            return "Deportivo con licencia oficial, ideal para partidas rápidas."
        if any(x in t for x in ("assassin", "resident evil", "diablo", "elden",
                                "dark souls", "witcher", "cyberpunk", "final fantasy",
                                "persona", "dragon quest", "monster hunter",
                                "tomb raider")):
            return "Título de acción y aventura muy bien valorado."
        if "dance" in t or "sing" in t:
            return "Para moverse y pasarlo bien en grupo."
        return (f"Buen juego para {plat}, de los que mantienen el precio." if plat
                else "Buen título, de los que mantienen el precio.")
    return ""


def _tipo_producto(titulo):
    t = (titulo or "").lower()
    for claves, tipo in (
            (("juego de mesa", "juegos de mesa"), "juego de mesa"),
            (("paña", "pana", "dodot", "pampers", "huggies"), "pañales"),
            (("cerveza",), "cerveza"),
            (("refresco", "coca-cola", "coca cola", "pepsi", "fanta", "aquarius",
              "zumo"), "refresco"),
            (("café", "cafe", "nespresso", "cápsulas", "capsulas"), "café"),
            (("aspirador", "roborock", "roomba", "dreame"), "aspiradora"),
            (("televisor", "smart tv", "bravia", "qled", "qned"), "televisor"),
            (("portátil", "portatil", "notebook", "macbook", "omnibook"), "portátil"),
            (("móvil", "movil", "5g", "smartphone", "iphone", "galaxy"), "móvil"),
            (("tablet", "ipad"), "tablet"),
            (("monitor",), "monitor"),
            (("auricular", "altavoz", "soundbar"), "audio"),
            (("mando", "cargador", "funda", "webcam"), "accesorio"),
            (("consola",), "consola")):
        if any(c in t for c in claves):
            return tipo
    return "videojuego"


def descripcion_gaming(d, chk):
    """Descripción breve, con gancho y en positivo (para retocar a mano)."""
    v = chk.get("precioreal") or {}
    tienda = nombre_tienda(d.get("tienda"))
    precio = d["precio"]
    habitual, de_tienda = habitual_de(d, chk)

    # 1) capa de IA: una descripción distinta y concreta para cada producto
    try:
        import ia as _ia
        if _ia.disponible():
            rebaja = None
            ahorro = None
            if habitual and habitual > precio:
                rebaja = round((1 - precio / habitual) * 100)
                ahorro = chollometro.eur(habitual - precio)
            texto_ia = _ia.descripcion(d["titulo"], {
                "precio": chollometro.eur(precio),
                "habitual": chollometro.eur(habitual) if habitual else None,
                "rebaja_pct": rebaja,
                "ahorro": ahorro,
                "minimo": (chollometro.eur(v["minimo_2a"])
                           if v.get("minimo_2a") else None),
                "tienda": tienda,
                "envio_gratis": d.get("envio_gratis"),
                "digital": _es_digital(d["titulo"]),
                "tipo": _tipo_producto(d["titulo"]),
            })
            if texto_ia:
                return texto_ia
    except Exception:
        pass

    # 2) respaldo sin IA: plantilla por tipo de producto
    partes = []

    gancho = _gancho(d["titulo"])
    if gancho:
        partes.append(gancho)

    if habitual and habitual > precio:
        pct = round((1 - precio / habitual) * 100)
        if de_tienda:
            partes.append(f"Ahora está a {chollometro.eur(precio)} € en {tienda}, "
                          f"un {pct}% por debajo de su precio anterior "
                          f"({chollometro.eur(habitual)} €).")
        else:
            partes.append(f"Ahora está a {chollometro.eur(precio)} € en {tienda}, "
                          f"un {pct}% por debajo de su precio habitual "
                          f"({chollometro.eur(habitual)} €).")
    elif tienda:
        partes.append(f"Ahora está a {chollometro.eur(precio)} € en {tienda}.")

    minimo = v.get("minimo_2a")
    if minimo and abs(minimo - precio) <= 0.05:
        partes.append("Además es su precio más bajo de los últimos dos años.")
    elif minimo and minimo < precio:
        partes.append(f"Está muy cerca de su mínimo de los últimos dos años "
                      f"({chollometro.eur(minimo)} €).")

    if "game key" in (d["titulo"] or "").lower():
        partes.append("Ojo: es un código de descarga, no un cartucho.")
    elif _es_digital(d["titulo"]):
        partes.append("Versión digital (código de descarga).")

    if tienda and not d.get("envio_gratis"):
        partes.append("Envío no incluido.")

    cierres = ["Precio comprobado hoy.", "Si te encaja, es buen momento.",
               "Buen momento para hacerte con él.", "Oferta comprobada hoy."]
    cierre = cierres[sum(map(ord, d["titulo"])) % len(cierres)]
    return " ".join(partes) + " " + cierre


def texto_gaming(d, chk):
    """Borrador para tecnología/gaming. El 'antes' es el de la propia tienda."""
    v = chk.get("precioreal") or {}
    tienda = nombre_tienda(d.get("tienda"))
    precio = d["precio"]
    habitual, _de_tienda = habitual_de(d, chk)
    nombre = chollometro.limpiar(d["titulo"])

    sufijo = ""
    if _es_digital(d["titulo"]) and not any(
            x in nombre.lower() for x in ("código", "codigo", "game key", "digital")):
        sufijo = " (código de descarga)"

    # Título solo con el nombre del producto (+ formato si aporta algo).
    # Sin precio, sin "(antes …)" y sin tienda: lo pide el formato de Chollometro.
    margen = 125 - len(sufijo)
    if len(nombre) > margen:
        nombre = nombre[:margen].rsplit(" ", 1)[0].rstrip(" ,-")
    titulo = nombre + sufijo

    return (f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
            f"PRECIO ACTUAL:\n{chollometro.eur(precio)}\n\n"
            f"PRECIO HABITUAL:\n{chollometro.eur(habitual or 0)}\n\n"
            f"ENLACE:\n{d['url']}\n\n"
            f"DESCRIPCIÓN:\n{descripcion_gaming(d, chk)}")


def borrador(d, chk):
    if d.get("promo") or d.get("categoria") == "mascotas":
        return texto_oferta(d)
    return texto_gaming(d, chk)


def enviar(d, chk, token, chat):
    """Envía la propuesta con botones y la registra en data/."""
    tipo = "cupon" if d.get("promo") else "oferta"
    gaming = not d.get("promo") and d.get("categoria") != "mascotas"
    habitual, de_tienda = habitual_de(d, chk)
    guardar = {"id": d["id"], "tipo": tipo, "titulo": d["titulo"],
               "precio": d["precio"], "precio_anterior": d.get("precio_anterior"),
               "precio_habitual": habitual,
               "habitual_de_tienda": de_tienda,
               "promo": d.get("promo"), "tienda": d["tienda"], "url": d["url"],
               "categoria": d.get("categoria"),
               "imagen": d.get("imagen"),
               "descripcion": descripcion_gaming(d, chk) if gaming else None,
               "fecha": datetime.now().isoformat(timespec="seconds")}
    PROPUESTA.write_text(json.dumps(guardar, ensure_ascii=False, indent=1),
                         encoding="utf-8")

    # la oferta entra en la bandeja: así el botón Publicar la encuentra
    ofertas = []
    if PENDING.exists():
        try:
            ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
        except Exception:
            ofertas = []
    existente = next((o for o in ofertas if o["id"] == d["id"]), None)
    registro = {
        "id": d["id"], "tienda": d["tienda"], "titulo": d["titulo"],
        "url": d["url"], "precio": d["precio"],
        "precio_anterior": d.get("precio_anterior"),
        "precio_habitual": habitual,
        "descuento": round((1 - d["precio"] / d["precio_anterior"]) * 100)
        if d.get("precio_anterior") else None,
        "categoria": d.get("categoria") or "mascotas",
        "videojuego": bool(d.get("videojuego")),
        "descripcion": guardar["descripcion"],
        "imagen": d.get("imagen"),
        "envio_gratis": bool(d.get("envio_gratis")),
        "fecha": guardar["fecha"], "estado": "pendiente",
        "propuesta": True,
    }
    if existente:
        existente.update(registro)
    else:
        ofertas.append(registro)
    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")

    notas = _notas(chk)
    texto = ("¿Publicamos esta en Chollometro?\n\n" + borrador(d, chk)
             + (f"\n\n{notas}" if notas else "")
             + f"\n\n🔗 Oferta original:\n{d['url']}"
             + "\n\n🖥️ Si tu PC está apagado, el botón no responderá: "
               "copia el borrador y publícalo a mano."
             + "\nAl pulsar Publicar compruebo precio y duplicado otra vez.")
    kb = {"inline_keyboard": [[
        {"text": "✅ Publicar", "callback_data": f"pub:{d['id']}"},
        {"text": "⏭ Otra", "callback_data": "otra"},
        {"text": "❌ Descartar", "callback_data": f"skip:{d['id']}"},
    ]]}
    imagen = d.get("imagen")
    resp = None
    if imagen:
        # propuesta con foto: si el borrador cabe en el pie de foto, va ahí;
        # si no, la foto lleva los botones y el borrador va en un segundo mensaje
        if len(texto) <= 1024:
            resp = requests.post(
                f"https://api.telegram.org/bot{token}/sendPhoto", timeout=30,
                json={"chat_id": chat, "photo": imagen, "caption": texto,
                      "reply_markup": kb})
        else:
            pie = (f"🖼️ {d['titulo'][:75]} — {chollometro.eur(d['precio'])} € en "
                   f"{nombre_tienda(d['tienda'])}\n¿Publicamos esta en Chollometro?")
            resp = requests.post(
                f"https://api.telegram.org/bot{token}/sendPhoto", timeout=30,
                json={"chat_id": chat, "photo": imagen, "caption": pie,
                      "reply_markup": kb})
            if resp.status_code == 200:
                requests.post(
                    f"https://api.telegram.org/bot{token}/sendMessage", timeout=30,
                    json={"chat_id": chat, "text": texto,
                          "disable_web_page_preview": True})
    if resp is None or resp.status_code != 200:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage", timeout=30,
            json={"chat_id": chat, "text": texto, "reply_markup": kb,
                  "disable_web_page_preview": True})
    if resp.status_code != 200:
        raise RuntimeError(f"Telegram {resp.status_code}: {resp.text[:150]}")
    try:
        dato = resp.json()
        print(f"telegram: chat={dato['result']['chat']['id']} "
              f"mensaje={dato['result']['message_id']} "
              f"longitud={len(texto)}", flush=True)
        with open(BASE / "data" / "telegram.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} id={d['id']} "
                    f"chat={dato['result']['chat']['id']} "
                    f"mensaje={dato['result']['message_id']} "
                    f"precio={d['precio']} {d['titulo'][:50]}\n")
    except Exception:
        pass

    enviadas = []
    if ENVIADAS.exists():
        try:
            enviadas = json.loads(ENVIADAS.read_text(encoding="utf-8"))
        except Exception:
            enviadas = []
    if d["id"] not in enviadas:
        enviadas.append(d["id"])
    ENVIADAS.write_text(json.dumps(enviadas), encoding="utf-8")
    return True


def manual(args, token, chat):
    """Propone una oferta concreta indicada por parámetros."""
    d = {
        "id": hashlib.md5(args.url.encode()).hexdigest()[:12],
        "tienda": args.tienda or revisar.tienda_de(args.url) or "tienda",
        "titulo": args.titulo,
        "url": args.url,
        "precio": args.precio,
        "precio_anterior": args.anterior,
        "categoria": args.categoria,
        "envio_gratis": args.envio_gratis,
        "fecha": datetime.now().isoformat(timespec="seconds"),
    }
    chk = revisar.revisar(d["titulo"], d["url"], d["precio"],
                          d.get("precio_anterior"), args.precioreal,
                          categoria=d.get("categoria"))
    print(("✅ PROPONIBLE\n" if chk["ok"] else "❌ RECHAZADA\n") + chk["texto"])
    if not chk["ok"]:
        print("\nNo se envía nada a Telegram.")
        return 1
    if args.seco:
        notas = _notas(chk)
        print("\n----- BORRADOR -----\n" + borrador(d, chk)
              + (f"\n\n{notas}" if notas else ""))
        print("\n(seco: no enviado)")
        return 0
    enviar(d, chk, token, chat)
    print("Propuesta enviada a Telegram.")
    return 0


def automatico(token, chat):
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    ya = set(json.loads(ENVIADAS.read_text(encoding="utf-8"))) if ENVIADAS.exists() else set()
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    permitidas = (cfg.get("publicacion") or {}).get("tiendas_permitidas") or []

    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and not d.get("propuesta")
            and not d.get("publicada")
            and d["id"] not in ya
            and (not permitidas or d.get("tienda") in permitidas)
            and d.get("estado") != "caducada"
            and 8 <= (d.get("precio") or 0) <= 200
            and ((d.get("descuento") or 0) >= 25
                 or any(x in (d.get("promo") or "").lower()
                        for x in ("50%", "40%", "30%", "2ª unidad", "regalo")))]
    cand.sort(key=lambda d: (0 if d.get("promo") else 1, -(d.get("descuento") or 0)))

    for d in cand[:8]:
        chk = revisar.revisar(d["titulo"], d["url"], float(d["precio"]),
                              d.get("precio_anterior"),
                              categoria=d.get("categoria"))
        if not chk["ok"]:
            print(f"descartada {d['titulo'][:45]}: " + "; ".join(chk["motivos"]))
            continue

        enviar(d, chk, token, chat)
        print("propuesta enviada")

        for o in ofertas:
            if o["id"] == d["id"]:
                o["propuesta"] = True
        PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                           encoding="utf-8")
        return 0

    print("No hay ofertas nuevas que proponer.")
    return 0


def main():
    p = argparse.ArgumentParser(description="Propone una oferta por Telegram")
    p.add_argument("--titulo")
    p.add_argument("--url")
    p.add_argument("--precio", type=float)
    p.add_argument("--anterior", type=float, default=None)
    p.add_argument("--tienda", default=None)
    p.add_argument("--categoria", default="gaming")
    p.add_argument("--precioreal", default=None,
                   help="URL exacta de la ficha en precioreal (variante correcta)")
    p.add_argument("--envio-gratis", action="store_true", dest="envio_gratis")
    p.add_argument("--seco", action="store_true",
                   help="muestra el borrador sin enviarlo a Telegram")
    args = p.parse_args()

    token, chat = cargar_cfg()
    if args.url and args.precio and args.titulo:
        raise SystemExit(manual(args, token, chat))
    raise SystemExit(automatico(token, chat))


if __name__ == "__main__":
    main()
