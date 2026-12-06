"""Import Flow exports and render private previews. No uploads or paid APIs."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path

VIDEO = {".mp4", ".mov", ".webm", ".mkv"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp"}
W, H, FPS = 720, 1280, 25

def read_json(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def normalized(name):
    p = Path(name)
    stem = re.sub(r"\s*\(\d+\)$", "", p.stem)
    return unicodedata.normalize("NFKC", stem).casefold() + p.suffix.casefold()

def resolve_media(folder, name):
    if not name:
        return None
    if Path(name).name != name or "/" in name or "\\" in name:
        raise ValueError("Nome de midia invalido: " + name)
    exact = folder / name
    if exact.is_file():
        return exact
    matches = sorted(p for p in folder.iterdir() if p.is_file()
                     and normalized(p.name) == normalized(name))
    if len(matches) > 1:
        raise ValueError("Midia ambigua: " + name)
    return matches[0] if matches else None

def import_order(p, partial=False):
    data = read_json(p)
    if not isinstance(data.get("cenas"), list) or not isinstance(data.get("produto"), dict):
        raise ValueError("JSON nao e um pedido de exportacao.")
    scenes = sorted(data["cenas"], key=lambda s: int(s["ordem"]))
    if not scenes or len(scenes) > 12:
        raise ValueError("Quantidade de cenas invalida.")
    if len({s["ordem"] for s in scenes}) != len(scenes):
        raise ValueError("Ordem de cenas duplicada.")
    found, missing = [], []
    for s in scenes:
        path = resolve_media(p.parent, s.get("arquivoVideo")) or resolve_media(p.parent, s.get("arquivoImagem"))
        if path and path.suffix.lower() in VIDEO | IMAGE and path.stat().st_size:
            found.append((s, path))
        else:
            missing.append(s["ordem"])
    if not found:
        raise ValueError("Nenhuma midia disponivel.")
    if missing and not partial:
        raise ValueError(f"Aguardando midias das cenas {missing}.")
    return data, found, missing

def script_for(data, found):
    # Explicit consumer-facing fields take precedence. Never narrate editing notes.
    name = data["produto"].get("nome", "")
    if "semélle" in name.casefold() or "semelle" in name.casefold():
        copy = {
            1: "Olha só esse kit capilar da Semélle!",
            2: "O QR Pro é um protetor térmico, e o gloss é um reparador de pontas.",
            3: "O kit vem com dois produtos para cuidar da finalização.",
            4: "Confira o modo de uso indicado na embalagem.",
            5: "Uma dupla para sua rotina de cuidados capilares.",
            6: "Gostou? Confira os detalhes do kit.",
        }
        return [(s, path, s.get("falaPublicitaria") or copy.get(s["ordem"], "Confira o produto."))
                for s, path in found]
    if not all(isinstance(s.get("falaPublicitaria"), str) and s["falaPublicitaria"].strip() for s, _ in found):
        raise ValueError("Inclua falaPublicitaria em cada cena: a narracao exportada pode conter instrucoes de edicao.")
    return [(s, path, s["falaPublicitaria"].strip()) for s, path in found]

def ff(*args, cwd=None):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", *map(str,args)],
                   check=True, cwd=cwd)

def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

def draw_overlay(path, text, first, last):
    from PIL import Image, ImageDraw, ImageFont
    import os
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    img = Image.new("RGBA", (W,H), (0,0,0,0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(fonts / "arialbd.ttf"), 24)
    d.rounded_rectangle((35,65,290,110),22,fill="#F8DCE4")
    d.text((162,87),"Garimpo da Ruth",font=f,fill="#69483E",anchor="mm")
    d.text((340,1175),"PRÉVIA PRIVADA • NÃO PUBLICAR",font=f,fill="white",
           stroke_width=2,stroke_fill="#241A18",anchor="mm")
    if last:
        d.rounded_rectangle((100,1030,580,1092),29,fill="#D98DA5")
        d.text((340,1061),"Confira o produto",font=f,fill="#38251E",anchor="mm")
    img.save(path)

def ass_time(s):
    cs = max(0, round(s*100))
    return f"{cs//360000}:{(cs//6000)%60:02}:{(cs//100)%60:02}.{cs%100:02}"

def write_subtitles(p, words, duration):
    # Approximate phrase timing from audio duration, not word-level alignment.
    chunks = [words[i:i+4] for i in range(0,len(words),4)]
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,43,&H00FFFFFF,&H00FFFFFF,&H001C1614,&H70000000,-1,0,0,0,100,100,0,0,1,3,1,2,55,110,320,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pos = 0
    for chunk in chunks:
        start = duration*pos/len(words)
        pos += len(chunk)
        end = duration*pos/len(words)
        safe = " ".join(chunk).replace("{","").replace("}","").replace("\\","")
        header += f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Default,,0,0,0,,{{\\\\fad(70,70)}}{safe}\n"
    p.write_text(header,encoding="utf-8-sig")

def render(p, output, partial=False):
    data, found, missing = import_order(p, partial)
    script = script_for(data, found)
    from teste_video_privado import load_voice, narrate
    voice = load_voice()
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        durations = []
        for i,(s,source,speech) in enumerate(script):
            duration = narrate(voice,speech,work/f"{i}.wav")
            if not 0.5 <= duration <= 15:
                raise ValueError("Narração fora do limite: " + speech)
            durations.append(duration)
            draw_overlay(work/f"{i}.png",speech,i==0,i==len(script)-1)
            write_subtitles(work/f"{i}.ass",speech.split(),duration)
            if source.suffix.lower() in VIDEO:
                if probe(source) <= 0:
                    raise ValueError("Video invalido: " + source.name)
                src = ["-stream_loop","-1","-i",source]
                filt = "[0:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,fps=25[bg]"
            else:
                src = ["-i",source]
                frames = int(duration*FPS+1)
                filt = ("[0:v]scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,"
                        f"zoompan=z='1+0.035*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=720x1280:fps=25[bg]")
            graph = filt + f";[bg][1:v]overlay=0:0,subtitles={i}.ass,fade=t=in:st=0:d=0.1,fade=t=out:st={max(0,duration-0.12)}:d=0.12[v]"
            ff("-y","-filter_complex_threads","2",*src,"-i",f"{i}.png","-i",f"{i}.wav",
               "-filter_complex",graph,"-map","[v]","-map","2:a:0","-t",duration,
               "-c:v","libx264","-preset","veryfast","-threads","2","-crf","23","-pix_fmt","yuv420p",
               "-c:a","aac","-ar","48000","-ac","2",f"{i}.mp4",cwd=work)
        (work/"concat.txt").write_text("".join(f"file '{i}.mp4'\n" for i in range(len(script))),encoding="utf-8")
        ff("-f","concat","-safe","0","-i","concat.txt","-c","copy","-movflags","+faststart","final.mp4",cwd=work)
        total = probe(work/"final.mp4")
        staging = output.with_suffix(".mp4.part")
        shutil.copyfile(work/"final.mp4",staging)
        staging.replace(output)
    report = {"status":"previa_privada","duracao":total,"cenas_ausentes":missing,
              "licenca_comercial":"a validar","publicacao":"proibida neste teste",
              "legendas":"tempo aproximado por grupos de palavras",
              "arquivo":output.name}
    output.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Previa pronta:",output,flush=True)

def scan(folder, out, partial=False):
    for p in sorted(folder.rglob("*.json")):
        if out == p.parent or out in p.parents:
            continue
        try:
            data = read_json(p)
            if not isinstance(data.get("cenas"),list) or not any("arquivoVideo" in s for s in data["cenas"]):
                continue
            data, found, missing = import_order(p,partial)
            key = hashlib.sha256(p.read_bytes())
            for _,m in found:
                # Include actual media content to prevent duplicate or stale results.
                with m.open("rb") as f:
                    for block in iter(lambda:f.read(1024*1024),b""):
                        key.update(block)
            name = re.sub(r"[^\w-]+","_",data["produto"].get("nome","produto")).strip("_")[:70]
            output = out / f"{name}_{key.hexdigest()[:12]}_PREVIA.mp4"
            if not output.exists():
                render(p,output,partial)
        except Exception as e:
            print(f"{p.name}: {e}",flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada",type=Path)
    ap.add_argument("--saida",type=Path,required=True)
    ap.add_argument("--monitorar",action="store_true")
    ap.add_argument("--parcial",action="store_true",help="Permite previa privada com cenas ausentes")
    ap.add_argument("--diagnostico",action="store_true")
    a=ap.parse_args()
    folder=a.entrada.resolve()
    out=a.saida.resolve()
    if not folder.is_dir():
        ap.error("Pasta de entrada inexistente.")
    if out == folder or folder in out.parents:
        ap.error("Escolha uma pasta de saida separada da entrada.")
    if a.diagnostico:
        for p in folder.rglob("*.json"):
            try:
                d,f,m=import_order(p,True)
                print(p.name, "encontradas:", [x.name for _,x in f], "ausentes:",m)
            except Exception as e:
                print(p.name,str(e))
        return
    out.mkdir(parents=True,exist_ok=True)
    while True:
        scan(folder,out,a.parcial)
        if not a.monitorar:
            break
        time.sleep(60)

if __name__ == "__main__":
    main()
