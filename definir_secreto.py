# -*- coding: utf-8 -*-
"""
Crea/actualiza el secreto CONFIG_YAML en GitHub (cifrado) y lanza el workflow.
Evita tener que hacerlo a mano en la web.

Uso:
    python definir_secreto.py            # solo crea el secreto
    python definir_secreto.py --lanzar   # crea el secreto y ejecuta el workflow
"""
import argparse
import base64
from pathlib import Path

import requests
import yaml
from nacl import encoding, public

BASE = Path(__file__).parent


def cfg():
    c = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    return c["github"]


def cabeceras(token):
    return {"Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "chollos"}


def cifrar(valor, clave_publica_b64):
    clave = public.PublicKey(clave_publica_b64.encode(), encoding.Base64Encoder())
    caja = public.SealedBox(clave)
    return base64.b64encode(caja.encrypt(valor.encode())).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lanzar", action="store_true")
    args = ap.parse_args()

    gh = cfg()
    h = cabeceras(gh["token"])
    raiz = f"https://api.github.com/repos/{gh['owner']}/{gh['repo']}"

    r = requests.get(raiz + "/actions/secrets/public-key", headers=h, timeout=20)
    if r.status_code != 200:
        raise SystemExit(f"No se pudo obtener la clave: {r.status_code} {r.text[:200]}")
    datos = r.json()

    contenido = (BASE / "config.yaml").read_text(encoding="utf-8")
    valor_cifrado = cifrar(contenido, datos["key"])

    r = requests.put(raiz + "/actions/secrets/CONFIG_YAML", headers=h, timeout=20,
                     json={"encrypted_value": valor_cifrado, "key_id": datos["key_id"]})
    if r.status_code not in (200, 201, 204):
        raise SystemExit(f"No se pudo crear el secreto: {r.status_code} {r.text[:200]}")
    print("✅ Secreto CONFIG_YAML creado/actualizado")

    if args.lanzar:
        r = requests.post(raiz + "/actions/workflows/chollos.yml/dispatches",
                          headers=h, timeout=20, json={"ref": gh.get("branch", "main")})
        if r.status_code in (200, 204):
            print("✅ Workflow lanzado (workflow_dispatch)")
            print("   Míralo en: https://github.com/"
                  f"{gh['owner']}/{gh['repo']}/actions")
        else:
            print(f"⚠️ No se pudo lanzar: {r.status_code} {r.text[:200]}")


if __name__ == "__main__":
    main()
