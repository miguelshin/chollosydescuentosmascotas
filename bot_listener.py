# -*- coding: utf-8 -*-
"""
Escucha los botones del mensaje de propuesta y publica en Chollometro.

- ✅ Publicar  -> re-verifica precio y duplicado, y publica (cupón u oferta)
- ⏭ Otra      -> propone la siguiente
- ❌ Descartar -> marca la oferta como descartada

Uso: python bot_listener.py   (dejar en segundo plano)
"""
import json
import re
import time
from pathlib import Path

import requests
import yaml

import chollometro
import finder
import proponer
import puente

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
PROPUESTA = BASE / "data" / "propuesta.json"
OFFSET = BASE / "data" / "tg_offset.json"


def cfg():
    c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = c["telegram"]
    return tg["bot_token"].strip(), str(tg["chat_id"]).strip()


def api(token, metodo, **datos):
    return requests.post(f"https://api.telegram.org/bot{token}/{metodo}",
                         json=datos, timeout=30)


def cargar_ofertas():
    return json.loads(PENDING.read_text(encoding="utf-8"))


def guardar_ofertas(ofertas):
    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")


def descargar_pending_github():
    """Trae data/pending.json del repo (para propuestas creadas en Actions)."""
    try:
        c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))["github"]
        url = (f"https://raw.githubusercontent.com/{c['owner']}/{c['repo']}/"
               f"{c.get('branch', 'main')}/data/pending.json")
        r = requests.get(url, timeout=20)
        if r.status_code == 200:
            PENDING.write_text(r.text, encoding="utf-8")
            print("pending sincronizado desde GitHub")
    except Exception as e:
        print("no se pudo sincronizar:", type(e).__name__)


def verificar_y_publicar(token, chat, oferta_id):
    ofertas = cargar_ofertas()
    d = next((o for o in ofertas if o["id"] == oferta_id), None)
    if not d:
        descargar_pending_github()
        ofertas = cargar_ofertas()
        d = next((o for o in ofertas if o["id"] == oferta_id), None)
    if not d:
        api(token, "sendMessage", chat_id=chat, text="No encuentro esa oferta.")
        return

    # 1) sigue existiendo la página
    precio, _ = finder.precio_actual(d["url"])
    if not precio:
        api(token, "sendMessage", chat_id=chat,
            text="⚠️ No he podido comprobar el precio. No publico.")
        return

    # 2) duplicado
    r = puente.enviar("buscar_chollo", q=" ".join(d["titulo"].split()[:4]))
    titulos = [x.get("t", "") for x in (r.get("data") or [])] if r.get("ok") else []
    palabras = [w for w in d["titulo"].lower().split() if len(w) > 3][:2]
    if any(all(p in t.lower() for p in palabras) for t in titulos):
        api(token, "sendMessage", chat_id=chat,
            text="⛔ Ya está publicada en Chollometro. No la subo.")
        return

    # 3) publicar
    if d.get("promo"):
        m = re.search(r"(\d{1,2})\s*%", d["promo"])
        pct = int(m.group(1)) if m else 20
        unidad = d["precio"]
        par = round(unidad + unidad * (1 - pct / 100), 2)
        antes = round(unidad * 2, 2)
        cand = {
            "url": chollometro.url_limpia(d["url"]),
            "titulo": (f"{chollometro.limpiar(d['titulo'])[:70]} "
                       f"{d.get('formato') or ''} (2 uds.) por "
                       f"{chollometro.eur(par)} €").strip(),
            "actual": chollometro.eur(par),
            "habitual": chollometro.eur(antes),
            "descripcion": descripcion_cupon(d),
        }
        res = puente.enviar("flujo_auto", candidatos=[cand], publicar=True)
    else:
        cand = {
            "url": chollometro.url_limpia(d["url"]),
            "titulo": f"{d['titulo'][:95]} por {chollometro.eur(d['precio'])} €",
            "actual": chollometro.eur(d["precio"]),
            "habitual": chollometro.eur(d.get("precio_anterior") or ""),
            "descripcion": chollometro.descripcion(d),
        }
        res = puente.enviar("flujo_auto", candidatos=[cand], publicar=True)

    ok = res.get("ok")
    datos = res.get("data")
    detalle = datos[0] if isinstance(datos, list) and datos else (datos or {})
    enviado = bool(ok and detalle.get("estado") == "enviado")
    url_oferta = detalle.get("url_oferta")

    if enviado:
        d["chollometro"] = True
        guardar_ofertas(ofertas)
        aviso = ("✅ Publicada y enviada a moderación"
                 if detalle.get("moderacion") else "✅ Publicada")
        texto = f"{aviso}:\n{d['titulo'][:80]}"
        if url_oferta:
            texto += f"\n\n🔗 {url_oferta}"
        api(token, "sendMessage", chat_id=chat, text=texto)
    else:
        motivo = detalle.get("texto") or res.get("error") or "sin confirmación"
        api(token, "sendMessage", chat_id=chat,
            text=f"⚠️ No puedo confirmar la publicación.\n{motivo[:300]}")


def detalles_nombre(d):
    try:
        import detalles
        info = detalles.analizar(d["titulo"])
        if info.get("marca"):
            return info["marca"]
    except Exception:
        pass
    return d["titulo"][:30]


def _par_txt(d):
    try:
        import chollometro
        ahora, _antes, _ = chollometro.precio_par(d)
        if ahora:
            return f"2 uds. {chollometro.eur(ahora)} €"
    except Exception:
        pass
    return "2 uds. con descuento"


def descripcion_cupon(d):
    marca = detalles_nombre(d)
    partes = [
        f"Promoción vigente en {d['tienda'].capitalize()}: {d['promo']} en {marca}.",
        "No hay código: el descuento se aplica solo al añadir la segunda unidad "
        "en el carrito.",
    ]

    try:
        import chollometro
        ahora, antes, pct = chollometro.precio_par(d)
        if ahora and antes:
            partes.append(
                f"Cuentas claras: dos unidades salen por "
                f"{chollometro.eur(ahora)} € frente a {chollometro.eur(antes)} € "
                f"({pct}% de ahorro real).")
    except Exception:
        pass

    partes.append("Se puede combinar entre referencias de la misma marca, así que "
                  "sirve para mezclar sabores o formatos.")
    partes.append("Consejo: comprueba en el carrito que aparece el descuento antes "
                  "de pagar, porque no se muestra en la ficha del producto.")
    partes.append("Precio y promoción comprobados al publicar; pueden cambiar.")
    return "\n\n".join(f"• {p}" if i else p for i, p in enumerate(partes))


def main():
    token, chat = cfg()
    offset = 0
    if OFFSET.exists():
        try:
            offset = json.loads(OFFSET.read_text(encoding="utf-8")).get("offset", 0)
        except Exception:
            pass

    print("escuchando botones...")
    while True:
        try:
            r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates",
                             params={"offset": offset, "timeout": 30}, timeout=45)
            datos = r.json()
        except Exception:
            time.sleep(5)
            continue

        for upd in datos.get("result", []):
            offset = upd["update_id"] + 1
            OFFSET.write_text(json.dumps({"offset": offset}), encoding="utf-8")

            cq = upd.get("callback_query")
            if not cq:
                continue
            data = cq.get("data", "")
            api(token, "answerCallbackQuery", callback_query_id=cq["id"])

            if data.startswith("pub:"):
                api(token, "sendMessage", chat_id=chat,
                    text="Comprobando precio y duplicados...")
                verificar_y_publicar(token, chat, data.split(":", 1)[1])
            elif data == "otra":
                proponer.main()
            elif data.startswith("skip:"):
                oid = data.split(":", 1)[1]
                ofertas = cargar_ofertas()
                for o in ofertas:
                    if o["id"] == oid:
                        o["estado"] = "descartada"
                guardar_ofertas(ofertas)
                api(token, "sendMessage", chat_id=chat, text="Descartada.")


if __name__ == "__main__":
    main()
