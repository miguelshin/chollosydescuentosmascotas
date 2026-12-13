# -*- coding: utf-8 -*-
"""
Publica N ofertas de mascotas en el canal (pensado para ejecutarse varias veces
al día desde el Programador de tareas).

Elige las mejores pendientes, evita repetir la misma tienda dos veces seguidas
y aplica el enlace de afiliado si está configurado.

Uso:
    python publicar_diario.py --n 1
    python publicar_diario.py --n 1 --simular
"""
import argparse
import json
from pathlib import Path

import yaml

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
LOG = BASE / "data" / "publicaciones.log"


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def cargar_config():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = cfg.get("telegram") or {}
    return (tg.get("bot_token") or "").strip(), cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--categoria", default="mascotas")
    ap.add_argument("--canal", default="nicho")
    ap.add_argument("--simular", action="store_true")
    args = ap.parse_args()

    token, cfg = cargar_config()
    afiliados = cfg.get("afiliados") or {}
    tg = cfg.get("telegram") or {}
    solo_web = (cfg.get("publicacion") or {}).get("solo_web") or []
    permitidas = (cfg.get("publicacion") or {}).get("tiendas_permitidas") or []
    canal = {"nicho": tg.get("canal_nicho"), "general": tg.get("canal_general")}[args.canal]

    if not PENDING.exists():
        log("sin bandeja de ofertas")
        return
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))

    candidatas = [d for d in ofertas
                  if d.get("categoria") == args.categoria
                  and not d.get("publicada")
                  and d.get("tienda") not in solo_web
                  and (not permitidas or d.get("tienda") in permitidas)
                  and d.get("estado") in ("aprobada", "pendiente")]

    # evitar repetir el mismo producto aunque tenga otro id/URL
    from detalles import analizar
    import unicodedata

    def firma(t):
        s = unicodedata.normalize("NFD", (t or "").lower())
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        return " ".join(w for w in s.split() if len(w) > 2)[:45]

    publicadas = {firma(d["titulo"]) for d in ofertas if d.get("publicada")}
    vistas = set(publicadas)
    filtradas = []
    for d in candidatas:
        f = firma(d["titulo"])
        if f in vistas:
            continue
        vistas.add(f)
        filtradas.append(d)
    candidatas = filtradas
    if not candidatas:
        log(f"no quedan ofertas de {args.categoria}")
        print(f"Sin ofertas de {args.categoria} para publicar.")
        return

    # mejores primero; rotar tienda para no repetir dos seguidas
    candidatas.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))
    ultima = next((d.get("tienda") for d in reversed(ofertas) if d.get("publicada")), None)
    if ultima and candidatas[0].get("tienda") == ultima and len(candidatas) > 1:
        candidatas.append(candidatas.pop(0))

    import afiliados as af
    import finder
    import publicar

    for d in candidatas[:args.n]:
        texto = publicar.texto_publicacion(d, afiliados)
        # Si el enlace va al blog (Amazon), comprobar que la página existe ya
        if d.get("tienda") == "amazon" and cfg["blog"].get("amazon_via_blog"):
            url_blog = f"{cfg['blog']['base_url'].rstrip('/')}/oferta/{d['id']}.html"
            try:
                import requests as _rq
                if _rq.head(url_blog, timeout=15, allow_redirects=True).status_code != 200:
                    msg = (f"SALTADA (blog no publicado): {d['titulo'][:50]}")
                    print("⚠️ " + msg)
                    log(msg)
                    continue
            except Exception:
                print(f"⚠️ no se pudo verificar {url_blog}; se omite")
                log(f"SALTADA (verificación falló): {d['titulo'][:50]}")
                continue
        imagen = d.get("imagen") or finder.imagen_og(d["url"])
        if args.simular:
            print(f"\n--- {d['tienda']} | {d['descuento']}% ---")
            print(texto)
            print("imagen:", (imagen or "(sin imagen)")[:80])
            continue
        ok, r = publicar.publicar_en(token, canal, texto, imagen)
        if ok:
            d["publicada"] = True
            d["estado"] = "aprobada"
            d["imagen"] = imagen
            try:
                d["mensaje_id"] = r.json().get("result", {}).get("message_id")
            except Exception:
                pass
            d["fecha_publicada"] = __import__("datetime").datetime.now().isoformat(timespec="seconds")
            try:
                import db
                db.registrar_publicacion(d, canal)
            except Exception:
                pass
            print(f"✅ {d['tienda']} -{d.get('descuento')}% {d['titulo'][:55]}")
            log(f"OK {d['tienda']} | {d.get('descuento')}% | {d['titulo'][:70]}")
        else:
            print(f"❌ {d['tienda']}: {r.status_code} {r.text[:120]}")
            log(f"FALLO {d['tienda']}: {r.status_code} {r.text[:150]}")
        if not args.simular:
            PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                               encoding="utf-8")
            import time
            time.sleep(1.2)


if __name__ == "__main__":
    main()
