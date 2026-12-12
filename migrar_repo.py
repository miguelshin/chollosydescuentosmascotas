# -*- coding: utf-8 -*-
"""
Migra el repositorio a la estructura que necesita GitHub Actions:

    /requirements.txt
    /*.py                  (scripts)
    /data/                 (estado: pendientes, precios, publicaciones)
    /docs/                 (blog generado; es lo que sirve GitHub Pages)
    /.github/workflows/    (automatización)

- No sube config.yaml (contiene tokens; va como secreto CONFIG_YAML)
- Borra los archivos antiguos que estaban en la raíz
- Cambia GitHub Pages a la carpeta /docs

Uso: python migrar_repo.py
"""
import base64
import hashlib
import sys
from pathlib import Path

import requests
import yaml

BASE = Path(__file__).parent
API = "https://api.github.com"

EXCLUIR_RAIZ = {"config.yaml"}
EXCLUIR_DIRS = {"__pycache__", "site", ".venv", "venv"}
EXCLUIR_EXT = {".log", ".txt", ".tmp", ".pyc"}

OBSOLETOS = [
    "index.html", "acerca.html", "afiliados.html", "contacto.html",
    "privacidad.html", "robots.txt", "sitemap.xml", "COMO-PUBLICAR.md",
    "_diagnostico.txt", "_test.txt",
]
OBSOLETOS_DIRS = ["oferta", "assets", "oferta22"]


def gh_cfg():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    gh = cfg["github"]
    gh.setdefault("branch", "main")
    return gh


def cabeceras(token):
    return {"Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"}


def blob_sha(datos):
    return hashlib.sha1(b"blob %d\0" % len(datos) + datos).hexdigest()


def archivos():
    salida = [BASE / "requirements.txt"]
    salida += [p for p in BASE.glob("*.py")]
    salida += [p for p in (BASE / "data").glob("*") if p.is_file()]
    salida += [p for p in (BASE / "docs").rglob("*") if p.is_file()]
    wf = BASE / ".github" / "workflows" / "chollos.yml"
    if wf.exists():
        salida.append(wf)

    limpios = []
    for p in salida:
        if not p.exists():
            continue
        if any(parte in EXCLUIR_DIRS for parte in p.relative_to(BASE).parts):
            continue
        if p.name in EXCLUIR_RAIZ:
            continue
        if p.suffix in EXCLUIR_EXT:
            continue
        limpios.append(p)
    return limpios


def main():
    gh = gh_cfg()
    h = cabeceras(gh["token"])
    owner, repo, branch = gh["owner"], gh["repo"], gh["branch"]
    raiz = f"{API}/repos/{owner}/{repo}"

    # rama actual
    r = requests.get(f"{raiz}/git/ref/heads/{branch}", headers=h, timeout=20)
    head = r.json()["object"]["sha"]
    base_tree = requests.get(f"{raiz}/git/commits/{head}",
                             headers=h, timeout=20).json()["tree"]["sha"]
    tree = requests.get(f"{raiz}/git/trees/{branch}", headers=h,
                        params={"recursive": "1"}, timeout=30).json()
    remotos = {e["path"]: e["sha"] for e in tree.get("tree", [])
               if e.get("type") == "blob"}

    # 1. borrar obsoletos (una sola operación)
    borrados = []
    for f in OBSOLETOS:
        if f in remotos:
            borrados.append({"path": f, "mode": "100644", "type": "blob", "sha": None})
            print(f"  - borrar {f}")
    for d in OBSOLETOS_DIRS:
        for path in list(remotos):
            if path.startswith(d + "/"):
                borrados.append({"path": path, "mode": "100644",
                                 "type": "blob", "sha": None})
        print(f"  - borrar carpeta {d}/")

    arbol = base_tree
    if borrados:
        for i in range(0, len(borrados), 60):
            trozo = borrados[i:i + 60]
            r = requests.post(f"{raiz}/git/trees", headers=h,
                              json={"base_tree": arbol, "tree": trozo}, timeout=90)
            if r.status_code not in (200, 201):
                print(f"  ✗ borrado bloque {i // 60 + 1}: {r.status_code} "
                      f"{r.text[:150]}")
                break
            arbol = r.json()["sha"]
        print(f"  borrados aplicados ({len(borrados)})")

    # 2. subir archivos nuevos o cambiados
    subidos = 0
    entradas = []
    for p in archivos():
        rel = p.relative_to(BASE).as_posix()
        datos = p.read_bytes()
        if remotos.get(rel) == blob_sha(datos):
            continue
        r = requests.post(f"{raiz}/git/blobs", headers=h,
                          json={"content": base64.b64encode(datos).decode(),
                                "encoding": "base64"}, timeout=30)
        if r.status_code not in (200, 201):
            print(f"  ✗ {rel}: {r.status_code}")
            continue
        entradas.append({"path": rel, "mode": "100644", "type": "blob",
                         "sha": r.json()["sha"]})
        subidos += 1
        if subidos % 25 == 0:
            print(f"  ... {subidos} archivos")

    if not entradas and arbol == base_tree:
        print("Nada que cambiar.")
    else:
        # una sola entrada por ruta (si algo se añade y borra, gana la última)
        por_ruta = {}
        for ent in entradas:
            por_ruta[ent["path"]] = ent
        entradas = list(por_ruta.values())

        TAM = 40
        for i in range(0, len(entradas), TAM):
            trozo = entradas[i:i + TAM]
            r = requests.post(f"{raiz}/git/trees", headers=h,
                              json={"base_tree": arbol, "tree": trozo},
                              timeout=90)
            if r.status_code not in (200, 201):
                print(f"  ✗ bloque {i // TAM + 1}: {r.status_code} {r.text[:160]}")
                print("    rutas:", [e["path"] for e in trozo][:10])
                sys.exit("❌ fallo creando el árbol")
            arbol = r.json()["sha"]
            print(f"  árbol {i + len(trozo)}/{len(entradas)}")

        r = requests.post(f"{raiz}/git/commits", headers=h, json={
            "message": "Estructura para GitHub Actions (blog en /docs)",
            "tree": arbol, "parents": [head]}, timeout=30)
        commit = r.json()["sha"]
        r = requests.patch(f"{raiz}/git/refs/heads/{branch}", headers=h,
                           json={"sha": commit}, timeout=30)
        print(f"✅ commit {commit[:8]} · {subidos} archivos subidos")

    # 3. Pages -> /docs
    r = requests.put(f"{raiz}/pages", headers=h, json={
        "source": {"branch": branch, "path": "/docs"}}, timeout=30)
    if r.status_code in (200, 201, 204):
        print("✅ GitHub Pages configurado en /docs")
    else:
        print(f"⚠️ Pages: {r.status_code} {r.text[:180]}")


if __name__ == "__main__":
    main()
