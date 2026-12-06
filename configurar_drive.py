"""Select synced Drive directories and launch the local Flow watcher."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog

ROOT = Path(__file__).resolve().parent
CONFIG = Path.home() / ".ruth_flow_config.json"

def select():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    source = filedialog.askdirectory(title="Selecione a pasta do Drive com os arquivos do Flow")
    if not source:
        root.destroy()
        raise SystemExit("Configuracao cancelada.")
    dest = filedialog.askdirectory(title="Selecione outra pasta do Drive para as previas prontas")
    root.destroy()
    if not dest:
        raise SystemExit("Configuracao cancelada.")
    source, dest = Path(source).resolve(), Path(dest).resolve()
    if source == dest or source in dest.parents or dest in source.parents:
        raise SystemExit("Escolha duas pastas separadas.")
    CONFIG.write_text(json.dumps({"entrada":str(source),"saida":str(dest)},ensure_ascii=False,indent=2),encoding="utf-8")
    return source, dest

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reconfigurar",action="store_true")
    ap.add_argument("--teste",action="store_true",help="Gera previa parcial privada uma vez")
    ap.add_argument("--diagnostico",action="store_true")
    a = ap.parse_args()
    if not CONFIG.exists() or a.reconfigurar:
        source,dest = select()
    else:
        conf = json.loads(CONFIG.read_text(encoding="utf-8"))
        source,dest = Path(conf["entrada"]),Path(conf["saida"])
    print("Entrada:",source,flush=True)
    print("Saida:",dest,flush=True)
    args = [sys.executable,"-u",str(ROOT/"importar_flow.py"),str(source),"--saida",str(dest)]
    if a.diagnostico:
        args.append("--diagnostico")
    elif a.teste:
        args.append("--parcial")
    else:
        args.append("--monitorar")
        print("Monitoramento ativo. Ctrl+C para parar. Mantenha o Drive e o computador ligados.",flush=True)
    try:
        subprocess.run(args,check=True,cwd=ROOT)
    except KeyboardInterrupt:
        print("Monitoramento encerrado.")

if __name__ == "__main__":
    main()
