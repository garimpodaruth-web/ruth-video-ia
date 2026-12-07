"""Windows supervisor for existing PRO renderer. No publishing or network APIs."""
import argparse
import contextlib
import hashlib
import json
import logging
from logging.handlers import RotatingFileHandler
import msvcrt
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from importar_flow import read_json, import_order, probe
from pedidos_automaticos import prepare
from sincronizar_catalogo import refresh
from qualidade_pro import inventory
from render_profissional import VERSION, MIN_DURATION, MAX_DURATION, plan, render

ROOT=Path(__file__).resolve().parent
STATE=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"RuthVideoIA"
STATE.mkdir(parents=True,exist_ok=True)
LOG=logging.getLogger("ruth")
LOG.setLevel(logging.INFO)
handler=RotatingFileHandler(STATE/"monitor.log",maxBytes=2_000_000,backupCount=3,encoding="utf-8")
handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
LOG.addHandler(handler)
LOG.addHandler(logging.StreamHandler(sys.stdout))

@contextlib.contextmanager
def single_instance():
    with (STATE/"monitor.lock").open("a+b") as f:
        f.seek(0,2)
        if f.tell()==0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise RuntimeError("Outro supervisor esta ativo.")
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def folders():
    c=read_json(Path.home()/".ruth_flow_config.json")
    src,dst=Path(c["entrada"]).resolve(),Path(c["saida"]).resolve()
    if src==dst or src in dst.parents or dst in src.parents:
        raise ValueError("Pastas de entrada e saida sobrepostas.")
    if not src.is_dir() or not dst.is_dir():
        raise OSError("Drive ainda indisponivel; aguardando sincronizacao.")
    return src,dst

def signature(p):
    st=p.stat()
    return (st.st_size,st.st_mtime_ns)

def digest(p,found):
    # Preserve existing PRO filenames, including already rendered previews.
    h=hashlib.sha256(VERSION.encode()+p.read_bytes())
    for _,m in found:
        with m.open("rb") as f:
            for b in iter(lambda:f.read(1024*1024),b""):
                h.update(b)
    return h.hexdigest()[:12]

def pass_once(src,dst,seen,retry,force=False):
    active=set()
    for p in sorted(src.rglob("*.json")):
        active.add(p)
        try:
            data=read_json(p)
            if not isinstance(data.get("cenas"),list) or not any(isinstance(s,dict) and "arquivoVideo" in s for s in data["cenas"]):
                continue
            data,found,missing=import_order(p,True)
            plan(data,found,missing)
            paths=[p]+[m for _,m in found]
            snap=tuple((str(m),signature(m)) for m in paths)
            old=seen.get(p)
            seen[p]=snap
            if not force and old!=snap:
                LOG.info("Aguardando estabilidade: %s",p.name)
                continue
            if retry.get(p,(None,0))[0]==snap and time.monotonic()<retry[p][1]:
                continue
            key=digest(p,found)
            if snap!=tuple((str(m),signature(m)) for m in paths):
                LOG.info("Arquivos mudaram durante leitura: %s",p.name)
                continue
            name=re.sub(r"[^\w-]+","_",data["produto"].get("nome","produto")).strip("_")[:70]
            output=dst/f"{name}_{key}_PRO_PREVIA.mp4"
            if output.exists():
                # Never overwrite an existing preview; flag invalid output for manual review.
                if not MIN_DURATION<=probe(output)<=MAX_DURATION:
                    raise ValueError("Previa existente com duracao invalida; revisar: "+output.name)
                if not output.with_suffix(".json").exists():
                    LOG.warning("MP4 existente sem relatorio; revisar: %s",output.name)
                continue
            LOG.info("Renderizando %s; cenas ausentes: %s",p.name,missing)
            render(p,output)
            LOG.info("Concluido: %s",output.name)
            retry.pop(p,None)
        except Exception:
            if time.monotonic()>=retry.get(p,(None,0))[1]:
                LOG.exception("Falha ou pedido incompleto: %s",p.name)
                retry[p]=(seen.get(p),time.monotonic()+300)
    for p in set(seen)-active:
        seen.pop(p,None)
        retry.pop(p,None)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--uma-vez",action="store_true")
    a=ap.parse_args()
    seen,retry={},{}
    image_seen={}
    with single_instance():
        LOG.info("Supervisor iniciado. Previews privadas, sem publicacao.")
        while True:
            try:
                src,dst=folders()
                refresh(LOG)
                prepare(src,image_seen,LOG)
                pass_once(src,dst,seen,retry,a.uma_vez)
                inventory(dst,LOG)
            except Exception:
                LOG.exception("Drive/configuracao indisponivel ou falha de leitura.")
                if a.uma_vez:
                    return 1
            if a.uma_vez:
                return 0
            time.sleep(60)

if __name__=="__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        LOG.info("Supervisor encerrado pelo usuario.")
    except Exception:
        LOG.exception("Supervisor encerrado por falha.")
        sys.exit(1)
