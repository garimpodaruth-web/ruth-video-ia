"""Technical QA and consolidated private preview inventory."""
import json
import math
import os
import subprocess
from pathlib import Path

def check_video(path, minimum=26, maximum=35.2):
    r = subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],
        capture_output=True,text=True,check=True,timeout=30,
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    d=json.loads(r.stdout)
    v=next((s for s in d["streams"] if s["codec_type"]=="video"),{})
    a=next((s for s in d["streams"] if s["codec_type"]=="audio"),{})
    duration=float(d["format"]["duration"])
    problems=[]
    if not math.isfinite(duration) or not minimum<=duration<=maximum: problems.append("duracao")
    if (v.get("width"),v.get("height"))!=(720,1280): problems.append("resolucao")
    if v.get("codec_name")!="h264": problems.append("codec_video")
    if a.get("codec_name")!="aac": problems.append("audio_ausente_ou_codec")
    return dict(arquivo=path.name,duracao=duration,largura=v.get("width"),altura=v.get("height"),
        audio=bool(a),problemas=problems,status="revisar" if problems else "tecnica_ok",
        publicacao="proibida",revisao_humana="fidelidade, licenca, audio audivel e legendas")

def write_json(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    os.replace(tmp,path)

def inventory(dst,log):
    entries=[]
    for p in sorted(dst.glob("*_PRO_PREVIA.mp4")):
        try:
            q=p.with_suffix(".qa.json")
            sig=[p.stat().st_size,p.stat().st_mtime_ns]
            item=json.loads(q.read_text(encoding="utf-8")) if q.exists() else {}
            if item.get("signature")!=sig:
                item=check_video(p)
                item["signature"]=sig
                write_json(q,item)
            entries.append(item)
        except Exception as e:
            entries.append(dict(arquivo=p.name,status="revisar",erro=type(e).__name__))
    summary=dict(total=len(entries),tecnica_ok=sum(e.get("status")=="tecnica_ok" for e in entries),
        revisar=sum(e.get("status")!="tecnica_ok" for e in entries),videos=entries,
        publicacao="proibida")
    target=dst/"RELATORIO_PRODUCAO.json"
    if not target.exists() or json.loads(target.read_text(encoding="utf-8"))!=summary:
        write_json(target,summary)
        log.info("Relatorio atualizado: %s videos, %s tecnicamente OK",summary["total"],summary["tecnica_ok"])
    return summary
