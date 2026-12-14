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


def descripcion_gaming(d, chk):
    """Descripción para publicar en Chollometro (sin la cabecera del borrador)."""
    v = chk.get("precioreal") or {}
    tienda = nombre_tienda(d.get("tienda"))
    precio = d["precio"]
    habitual, de_tienda = habitual_de(d, chk)

    lineas = []
    pct_tienda = round((1 - precio / habitual) * 100) if habitual and habitual > precio else None
    if pct_tienda:
        if de_tienda:
            lineas.append(f"• Precio de la tienda: {chollometro.eur(precio)} € frente a "
                          f"{chollometro.eur(habitual)} € ({pct_tienda}% menos).")
        else:
            lineas.append(f"• Precio habitual (mediana de los últimos 90 días en las "
                          f"tiendas que seguimos): {chollometro.eur(habitual)} €. "
                          f"Ahora está un {pct_tienda}% por debajo.")

    minimo = v.get("minimo_2a")
    if minimo:
        if abs(minimo - precio) <= 0.05:
            lineas.append("• precioreal lo registra como el precio más bajo de los "
                          "últimos 2 años para esta versión.")
        elif minimo < precio:
            txt = f"• Mínimo de los últimos 2 años: {chollometro.eur(minimo)} €"
            if v.get("fecha_minimo"):
                txt += f" ({v['fecha_minimo']})"
            lineas.append(txt + ".")

    dias = v.get("dias_mas_barato")
    if dias is not None:
        if dias == 0:
            lineas.append("• Es el precio más bajo de los últimos 90 días.")
        elif dias <= 3:
            lineas.append(f"• Solo {dias} de los últimos 90 días estuvo más barato.")

    if "game key" in (d["titulo"] or "").lower():
        lineas.append("• Game Key Card: incluye un código de descarga, no un "
                      "cartucho. Hay que descargarlo en la consola.")
    elif _es_digital(d["titulo"]) and "game key" not in (d["titulo"] or "").lower():
        lineas.append("• Formato digital: se entrega un código de descarga "
                      "para la consola, no un cartucho.")

    mejor = v.get("mejor_nueva")
    if mejor and mejor.get("tienda") and mejor["tienda"] != d.get("tienda"):
        lineas.append(f"• Mejor precio entre las tiendas que sigue precioreal: "
                      f"{chollometro.eur(mejor['precio'])} € en "
                      f"{nombre_tienda(mejor['tienda'])}.")

    envio = "" if d.get("envio_gratis") else " (envío no incluido)"
    return (f"En {tienda}{envio}.\n\n" + "\n".join(lineas)
            + "\n\nPrecio comprobado hoy y puede variar.")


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

    cola = f" por {chollometro.eur(precio)}€"
    if habitual and habitual > precio:
        cola += f" (antes {chollometro.eur(habitual)}€)"
    cola += f" en {tienda}"

    margen = 140 - len(sufijo) - len(cola)
    if len(nombre) > margen:
        nombre = nombre[:margen].rsplit(" ", 1)[0].rstrip(" ,-")
    titulo = nombre + sufijo + cola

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
