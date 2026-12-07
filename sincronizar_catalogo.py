"""Read only the private catalog via git; never merge or execute remote code."""
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parent
LAST = 0
EXPECTED = "garimpodaruth-web/ruth-video-ia"

def validate(raw):
    data = json.loads(raw)
    if data.get("schema") != 1 or not isinstance(data.get("products"), list):
        raise ValueError("Esquema invalido")
    ids = set()
    for row in data["products"]:
        key = row.get("id","")
        if not re.fullmatch(r"(TT|SH|AMZ)-[0-9]{8}-[0-9]+", key) or key in ids:
            raise ValueError("ID invalido ou duplicado")
        if not isinstance(row.get("nome"), str) or not row["nome"].strip():
            raise ValueError("Nome ausente")
        if any(not isinstance(v,str) for v in row.values()):
            raise ValueError("Campo invalido")
        ids.add(key)
    if not ids:
        raise ValueError("Catalogo vazio; preservar copia anterior")
    return data

def refresh(log, force=False):
    global LAST
    now = time.monotonic()
    if not force and LAST and now-LAST < 300:
        return
    LAST = now
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, env=env,
            timeout=45, stderr=subprocess.PIPE,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    try:
        url = git("remote","get-url","origin").decode().strip()
        if url not in ("https://github.com/"+EXPECTED, "https://github.com/"+EXPECTED+".git", "git@github.com:"+EXPECTED+".git"):
            raise ValueError("Origem Git nao reconhecida")
        git("fetch","--no-tags","origin","refs/heads/main:refs/remotes/origin/main")
        raw = git("show","refs/remotes/origin/main:catalogo_ruth.json")
        data = validate(raw)
        target = ROOT / "catalogo_cache.json"
        if target.exists() and target.read_bytes()==raw:
            return
        tmp = target.with_suffix(".tmp")
        tmp.write_bytes(raw)
        os.replace(tmp,target)
        log.info("Catalogo sincronizado: %s produtos",len(data["products"]))
    except Exception as e:
        log.warning("Sincronizacao indisponivel (%s); usando ultima copia local",type(e).__name__)
