"""Professional private preview from existing Flow media. No network or paid APIs."""
import argparse
import hashlib
import json
import math
import re
import shutil
import tempfile
import time
from pathlib import Path

from importar_flow import import_order, ff, probe, ass_time, read_json, VIDEO

VERSION = "pro2-vitrine"
MIN_DURATION = 26
MAX_DURATION = 35.2
SEMELLE = [
    ("Quer dar mais atenção à finalização do seu cabelo?", ["finalização"]),
    ("Conheça o kit capilar da Semélle.", ["Semélle"]),
    ("O QR Pro é um protetor térmico.", ["QR", "Pro", "térmico"]),
    ("E o gloss é um reparador de pontas.", ["gloss", "pontas"]),
    ("São dois produtos para complementar sua rotina de cuidados.", ["dois", "cuidados"]),
    ("Gostou desse achadinho? Confira os detalhes do produto!", ["achadinho", "Confira"]),
]

def plan(data, found, missing):
    name = data["produto"].get("nome", "")
    is_kit = "semelle" in name.casefold() or "semélle" in name.casefold()
    scenes = sorted(data["cenas"], key=lambda s: int(s["ordem"]))
    sources = {int(s["ordem"]): p for s,p in found}
    existing = list(sources.values())
    if not is_kit and missing:
        raise ValueError("Aguardando midias; reutilizacao parcial somente no teste Semelle.")
    if is_kit and len(scenes) == 6:
        copy = SEMELLE
    else:
        copy = []
        for s in scenes:
            speech = s.get("falaPublicitaria", "")
            if not isinstance(speech,str) or not speech.strip():
                raise ValueError("Inclua falaPublicitaria revisada em cada cena.")
            keywords = s.get("palavrasDestaque", [])
            copy.append((speech.strip(), keywords if isinstance(keywords,list) else []))
    result = []
    for i,(s,(speech,keywords)) in enumerate(zip(scenes,copy)):
        n = int(s["ordem"])
        source = sources.get(n) or existing[i % len(existing)]
        result.append((n,source,speech,keywords,n not in sources))
    return result

def safe_ass(text):
    return str(text).replace("{","").replace("}","").replace("\\","").replace("\n"," ")

def captions(path,speech,keywords,audio_duration,slot,lead):
    words = speech.split()
    if not words:
        raise ValueError("Narração vazia.")
    # Approximate timing by word length; no forced alignment.
    weights = [max(2,len(w.strip(".,!?"))) for w in words]
    total = sum(weights)
    keys = {str(w).casefold().strip(".,!?") for w in keywords}
    h = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,55,&H00FFFFFF,&H00FFFFFF,&H00241918,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,2,65,100,340,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pos = 0
    for i in range(0,len(words),3):
        chunk = words[i:i+3]
        start = lead + audio_duration*pos/total
        pos += sum(weights[i:i+3])
        end = min(slot,lead+audio_duration*pos/total)
        styled = []
        for word in chunk:
            w = safe_ass(word)
            if word.casefold().strip(".,!?") in keys:
                w = r"{\1c&H0073D8FF&}" + w + r"{\1c&H00FFFFFF&}"
            styled.append(w)
        h += f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Default,,0,0,0,,"
        h += r"{\fad(60,60)}" + " ".join(styled) + "\n"
    path.write_text(h,encoding="utf-8-sig")

def overlay(path,first,last):
    import os
    from PIL import Image, ImageDraw, ImageFont
    fonts = Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    img = Image.new("RGBA",(720,1280),(0,0,0,0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(fonts/"arialbd.ttf"),26)
    small = ImageFont.truetype(str(fonts/"arialbd.ttf"),22)
    d.rounded_rectangle((38,76,304,124),22,fill="#F8DCE4")
    d.text((171,100),"Garimpo da Ruth",font=f,fill="#69483E",anchor="mm")
    d.text((320,1110),"PRÉVIA PRIVADA • NÃO PUBLICAR",font=small,fill="white",
           stroke_width=2,stroke_fill="#241A18",anchor="mm")
    if last:
        d.rounded_rectangle((64,977,580,1040),30,fill="#F8DCE4")
        d.text((322,1008),"Confira os detalhes do kit",font=f,fill="#38251E",anchor="mm")
    img.save(path)

def vitrine_card(path, product):
    """Original instructional graphic, not a fabricated TikTok screenshot."""
    import os
    import textwrap
    from PIL import Image, ImageDraw, ImageFont
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    def font(size):
        return ImageFont.truetype(str(fonts / "arialbd.ttf"), size)
    im = Image.new("RGB", (720, 1280), "#FFF3EA")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((48, 76, 600, 148), 28, fill="#E7A9BA")
    d.text((324, 112), "GARIMPO DA RUTH", font=font(30), fill="#56392E", anchor="mm")
    d.text((324, 220), "Como encontrar", font=font(48), fill="#56392E", anchor="mm")
    d.text((324, 278), "este produto?", font=font(48), fill="#56392E", anchor="mm")
    for i, (line1, line2) in enumerate([
        ("Abra nosso perfil", "no TikTok"),
        ("Toque na sacola", "da vitrine"),
        ("Escolha este produto", "e abra os detalhes"),
    ]):
        y = 352 + i * 153
        d.rounded_rectangle((48, y, 600, y+130), 24, fill="#FFFFFF")
        d.ellipse((69, y+35, 129, y+95), fill="#E7A9BA")
        d.text((99, y+65), str(i+1), font=font(34), fill="#56392E", anchor="mm")
        d.text((150, y+24), line1, font=font(30), fill="#56392E")
        d.text((150, y+67), line2, font=font(27), fill="#69483E")
    name = " ".join(str(product).split())
    # Wrap by measured pixels, preserve the name in the report.
    words = name.split()
    lines, line = [], ""
    for word in words:
        trial = (line + " " + word).strip()
        if line and d.textlength(trial, font=font(27)) > 500:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    for i, line in enumerate(lines[:3]):
        if i == 2 and len(lines) > 3:
            line += "..."
        d.text((324, 855+i*36), line, font=font(27), fill="#56392E", anchor="mm")
    d.text((324, 1005), "Se disponível na vitrine", font=font(26), fill="#69483E", anchor="mm")
    d.text((324, 1100), "PRÉVIA PRIVADA • NÃO PUBLICAR", font=font(22), fill="#56392E", anchor="mm")
    im.save(path)

def render_vitrine(work, voice, product):
    speech = "Abra nosso perfil, toque na sacola da vitrine e procure este produto."
    duration = narrate_for_vitrine(voice, speech, work / "vitrine.wav")
    slot = math.ceil(max(6.0, duration + 0.40) * 25) / 25
    if slot > 10:
        raise ValueError("Tutorial da vitrine excedeu 10 segundos.")
    vitrine_card(work / "vitrine.png", product)
    ff("-y", "-loop", "1", "-framerate", "25", "-i", "vitrine.png",
       "-i", "vitrine.wav", "-map", "0:v:0", "-map", "1:a:0",
       "-af", "highpass=f=75,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000,adelay=120:all=1,apad",
       "-t", f"{slot:.3f}", "-c:v", "libx264", "-preset", "veryfast",
       "-threads", "2", "-crf", "21", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
       "vitrine.mp4", cwd=work)
    return slot

def narrate_for_vitrine(voice, speech, path):
    from teste_video_privado import narrate
    return narrate(voice, speech, path)

def render(p,output):
    data,found,missing = import_order(p,True)
    shots = plan(data,found,missing)
    from teste_video_privado import load_voice,narrate
    voice = load_voice()
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():
        return
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        spoken=[]
        for i,(_,_,speech,_,_) in enumerate(shots):
            spoken.append(narrate(voice,speech,work/f"{i}.wav"))
        # Use measured audio duration, rounded to whole 25-fps frames.
        # No artificial speeding of speech, no clipping.
        minimum=[max(2.3,d+0.32) for d in spoken]
        target=max(22.0,sum(minimum))
        if target>24.8:
            raise ValueError("Roteiro longo demais para 25 segundos; reduza as falas.")
        slots=[math.ceil((v+(target-sum(minimum))/len(shots))*25)/25 for v in minimum]
        if sum(slots)>25:
            raise ValueError("Roteiro excede 25 segundos.")
        for i,((n,source,speech,keys,reused),dur,slot) in enumerate(zip(shots,spoken,slots)):
            overlay(work/f"{i}.png",i==0,i==len(shots)-1)
            captions(work/f"{i}.ass",speech,keys,dur,slot,0.12)
            frames=round(slot*25)
            if source.suffix.lower() in VIDEO:
                length=probe(source)
                if length<=0:
                    raise ValueError("Video invalido.")
                # Alternate start offsets and modest crops on reused shots.
                offset=min(max(0,length-slot), (i//2)*0.65) if reused else 0
                zoom=1.06 if reused and i%2==0 else 1.0
                width=round(720*zoom/2)*2
                height=round(1280*zoom/2)*2
                src=["-stream_loop","-1","-ss",f"{offset:.3f}","-i",source]
                bg=(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
                    "crop=720:1280,setsar=1,fps=25,setpts=PTS-STARTPTS[bg]")
            else:
                src=["-i",source]
                z=f"1+0.05*on/{max(1,frames-1)}" if i%2==0 else f"1.05-0.05*on/{max(1,frames-1)}"
                bg=("[0:v]scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,"
                    f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=720x1280:fps=25,setsar=1[bg]")
            # Gentle dip between shots, not a true crossfade.
            graph=bg+f";[bg][1:v]overlay=0:0,subtitles={i}.ass,fade=t=in:st=0:d=0.12,fade=t=out:st={slot-0.14:.3f}:d=0.14[v]"
            af="highpass=f=75,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000,adelay=120:all=1,apad"
            ff("-y","-filter_complex_threads","2",*src,"-i",f"{i}.png","-i",f"{i}.wav",
               "-filter_complex",graph,"-map","[v]","-map","2:a:0","-af",af,
               "-t",f"{slot:.3f}","-c:v","libx264","-preset","veryfast","-threads","2",
               "-crf","21","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-ac","2",
               f"{i}.mp4",cwd=work)
        tutorial_duration = render_vitrine(work, voice, data["produto"].get("nome", "Produto"))
        (work/"concat.txt").write_text("".join(f"file '{i}.mp4'\n" for i in range(len(shots))) + "file 'vitrine.mp4'\n",encoding="utf-8")
        ff("-f","concat","-safe","0","-i","concat.txt","-c","copy","-movflags","+faststart","final.mp4",cwd=work)
        duration=probe(work/"final.mp4")
        if not MIN_DURATION<=duration<=MAX_DURATION:
            raise ValueError(f"Duracao final inesperada: {duration:.2f}s")
        staging=output.with_suffix(".mp4.part")
        shutil.copyfile(work/"final.mp4",staging)
        staging.replace(output)
    report={"versao":VERSION,"status":"previa_privada","duracao":duration,
            "tutorial_vitrine":{"duracao":tutorial_duration,"produto":data["produto"].get("nome",""),"disponibilidade":"confirmar antes de publicar"},
            "cenas_originais_ausentes":missing,"reutilizacao":[n for n,_,_,_,r in shots if r],
            "legendas":"sincronia aproximada","voz":"Dora; licenca comercial a validar",
            "roteiro":[s for _,_,s,_,_ in shots],"publicacao":"nao autorizada"}
    output.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Previa PRO pronta ({duration:.2f}s): {output}",flush=True)

def scan(source,dest):
    for p in sorted(source.rglob("*.json")):
        try:
            data=read_json(p)
            if not isinstance(data.get("cenas"),list) or not any(isinstance(s,dict) and "arquivoVideo" in s for s in data["cenas"]):
                continue
            data,found,missing=import_order(p,True)
            plan(data,found,missing)
            key=hashlib.sha256(VERSION.encode()+p.read_bytes())
            for _,m in found:
                with m.open("rb") as f:
                    for b in iter(lambda:f.read(1024*1024),b""):
                        key.update(b)
            name=re.sub(r"[^\w-]+","_",data["produto"].get("nome","produto")).strip("_")[:70]
            output=dest/f"{name}_{key.hexdigest()[:12]}_PRO_PREVIA.mp4"
            if not output.exists():
                render(p,output)
        except Exception as e:
            print(f"{p.name}: {e}",flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--monitorar",action="store_true")
    ap.add_argument("--entrada",type=Path)
    ap.add_argument("--saida",type=Path)
    a=ap.parse_args()
    if (a.entrada is None)!=(a.saida is None):
        ap.error("Informe ambas as pastas ou nenhuma.")
    if a.entrada is None:
        cfg=read_json(Path.home()/".ruth_flow_config.json")
        source,dest=Path(cfg["entrada"]).resolve(),Path(cfg["saida"]).resolve()
    else:
        source,dest=a.entrada.resolve(),a.saida.resolve()
    if not source.is_dir() or source==dest or source in dest.parents or dest in source.parents:
        ap.error("Pastas invalidas ou sobrepostas.")
    dest.mkdir(parents=True,exist_ok=True)
    print("Entrada:",source,"\nSaida:",dest,flush=True)
    while True:
        scan(source,dest)
        if not a.monitorar:
            break
        time.sleep(60)

if __name__=="__main__":
    main()
