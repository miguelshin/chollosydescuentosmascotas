# -*- coding: utf-8 -*-
"""
Sube la carpeta site/ al repositorio de GitHub usando la API (sin git instalado).

Necesita un token en config.yaml:
    github:
      owner: "miguelshin"
      repo:  "chollosydescuentosmascotas"
      branch: "main"
      token: "github_pat_..."

El token debe ser *fine-grained*, con permiso Contents: Read and write
solo sobre ese repositorio.

Uso:
    python subir_github.py            # sube los cambios
    python subir_github.py --dry-run  # dice qué subiría
"""
import argparse
import base64
import re
import sys
from pathlib import Path

import requests
import yaml

BASE = Path(__file__).parent
SITE = BASE / "docs"
API = f"https://api.github.com"


def cargar_cfg():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    gh = cfg.get("github") or {}
    falta = [k for k in ("owner", "repo", "token") if not gh.get(k)]
    if falta:
        sys.exit("❌ Falta en config.yaml -> github: " + ", ".join(falta))
    gh.setdefault("branch", "main")
    return gh


def cabeceras(token):
    return {"Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"}


def git_blob_sha(datos):
    """SHA que usa git para un blob: sha1('blob <tamaño>\\0' + contenido)."""
    import hashlib
    return hashlib.sha1(b"blob %d\0" % len(datos) + datos).hexdigest()


def arbol_remoto(h, raiz, branch):
    """Mapa ruta -> sha de los archivos que ya hay en la rama."""
    r = requests.get(f"{raiz}/git/trees/{branch}", headers=h,
                     params={"recursive": "1"}, timeout=30)
    if r.status_code != 200:
        return {}
    return {e["path"]: e["sha"] for e in r.json().get("tree", [])
            if e.get("type") == "blob"}


def archivos_locales():
    return [p for p in SITE.rglob("*") if p.is_file()]


SECRETOS = [
    (r"github_pat_[A-Za-z0-9_]{20,}", "token de GitHub"),
    (r"ghp_[A-Za-z0-9]{30,}", "token de GitHub (clásico)"),
    (r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}", "token de bot de Telegram"),
    (r"aws_access_key|BEGIN (RSA|OPENSSH) PRIVATE KEY", "clave privada"),
]


def comprobar_secretos(ficheros):
    """Aborta si algún archivo de site/ contiene algo que parezca un secreto."""
    problemas = []
    for p in ficheros:
        try:
            if p.stat().st_size > 2_000_000:
                continue
            texto = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for patron, nombre in SECRETOS:
            if re.search(patron, texto):
                problemas.append(f"{p.relative_to(SITE).as_posix()} -> {nombre}")
    if problemas:
        print("❌ ABORTADO: se han encontrado posibles secretos en site/:")
        for x in problemas:
            print("   ", x)
        sys.exit(1)


def subir(gh, dry_run=False):
    h = cabeceras(gh["token"])
    owner, repo, branch = gh["owner"], gh["repo"], gh["branch"]
    raiz = f"{API}/repos/{owner}/{repo}"

    # 1. rama actual
    r = requests.get(f"{raiz}/git/ref/heads/{branch}", headers=h, timeout=20)
    if r.status_code != 200:
        sys.exit(f"❌ No se pudo leer la rama {branch}: {r.status_code} {r.text[:200]}")
    head_sha = r.json()["object"]["sha"]

    r = requests.get(f"{raiz}/git/commits/{head_sha}", headers=h, timeout=20)
    base_tree = r.json()["tree"]["sha"]

    # 2. blobs
    ficheros = archivos_locales()
    comprobar_secretos(ficheros)

    # solo sube lo que ha cambiado respecto a lo que ya hay en el repo
    remotos = arbol_remoto(h, raiz, branch)
    pendientes = []
    for p in ficheros:
        rel = p.relative_to(SITE).as_posix()
        datos = p.read_bytes()
        if remotos.get(rel) == git_blob_sha(datos):
            continue
        pendientes.append((p, rel, datos))

    if not pendientes:
        print("✅ El blog ya está actualizado, no hay cambios.")
        return

    print(f"Subiendo {len(pendientes)} archivos cambiados de {len(ficheros)} "
          f"a {owner}/{repo}@{branch}...")
    entradas = []
    for i, (p, rel, datos) in enumerate(pendientes, 1):
        contenido = base64.b64encode(datos).decode()
        if dry_run:
            print(f"  (dry) {rel}")
            continue
        r = requests.post(f"{raiz}/git/blobs", headers=h,
                          json={"content": contenido, "encoding": "base64"}, timeout=30)
        if r.status_code not in (200, 201):
            print(f"  ✗ {rel}: {r.status_code} {r.text[:120]}")
            continue
        entradas.append({"path": rel, "mode": "100644", "type": "blob",
                         "sha": r.json()["sha"]})
        if i % 10 == 0:
            print(f"  ... {i}/{len(pendientes)}")

    if dry_run:
        return

    # 3. árbol, commit y actualización de la rama
    r = requests.post(f"{raiz}/git/trees", headers=h,
                      json={"base_tree": base_tree, "tree": entradas}, timeout=30)
    if r.status_code not in (200, 201):
        sys.exit(f"❌ No se pudo crear el árbol: {r.status_code} {r.text[:200]}\n"
                 f"   Suele ser falta de permiso 'Contents: Read and write' en el token.")
    arbol = r.json()["sha"]

    r = requests.post(f"{raiz}/git/commits", headers=h, json={
        "message": "Actualizar ofertas del blog",
        "tree": arbol, "parents": [head_sha]}, timeout=30)
    commit = r.json()["sha"]

    r = requests.patch(f"{raiz}/git/refs/heads/{branch}", headers=h,
                       json={"sha": commit}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"❌ No se pudo actualizar la rama: {r.status_code} {r.text[:200]}")

    print(f"✅ Publicado {commit[:8]} · {len(entradas)} archivos")
    print(f"   https://{owner.lower()}.github.io/{repo}/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    subir(cargar_cfg(), args.dry_run)
