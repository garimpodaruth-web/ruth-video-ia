"""Render a private POV product preview with authorized local footage and Dora."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont
from teste_video_privado import load_voice, narrate

W, H = 720, 1280
FPS = 25
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
STILLS = {".jpg", ".jpeg", ".png", ".webp"}

def run(*args, cwd=None):
    subprocess.run(args, check=True, cwd=cwd)

def caption(draw, text, y, size, fill, outline=0, width=560):
    while size >= 22:
        f = ImageFont.truetype(str(FONTS / "arialbd.ttf"), size)
        lines = []
        line = ""
        for word in text.split():
            trial = (line + " " + word).strip()
            if line and f.getlength(trial) > width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        if len(lines) <= 3 and all(f.getlength(s) <= width for s in lines):
            break
        size -= 2
    else:
        raise ValueError("Texto muito longo: use frases curtas.")
    for line in lines:
        draw.text((340, y), line, font=f, fill=fill, anchor="mt",
                  stroke_width=outline, stroke_fill="#251D1B")
        y += int(size * 1.22)

def overlay(path, hook, phrase, last):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((24, 64, 284, 108), 21, fill="#F8DCE4")
    f = ImageFont.truetype(str(FONTS / "arialbd.ttf"), 21)
    d.text((154, 86), "Garimpo da Ruth", font=f, fill="#69483E", anchor="mm")
    if hook:
        caption(d, hook, 155, 50, "#FFFFFF", 4)
    if phrase:
        caption(d, phrase, 895, 48, "#FFFFFF", 4)
    if last:
        d.rounded_rectangle((110, 1040, 570, 1110), 30, fill="#D98DA5")
        caption(d, "Confira o produto", 1056, 34, "#38251E")
    d.text((340, 1190), "TESTE PRIVADO - NAO PUBLICAR", font=f,
           fill="#FFFFFF", stroke_width=2, stroke_fill="#251D1B", anchor="mm")
    img.save(path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pedido", type=Path)
    ap.add_argument("--saida", type=Path, default=Path("saida/pov_privado.mp4"))
    args = ap.parse_args()
    base = args.pedido.resolve().parent
    data = json.loads(args.pedido.read_text(encoding="utf-8-sig"))
    scenes = data["scenes"]
    if not 2 <= len(scenes) <= 8:
        raise ValueError("Use de 2 a 8 cenas.")
    media = []
    for scene in scenes:
        if scene.get("media_authorized") is not True:
            raise ValueError("Confirme a autorizacao de uso da midia de cada cena.")
        p = (base / scene["media"]).resolve()
        if not p.is_file():
            raise FileNotFoundError(p)
        if not scene.get("speech", "").strip():
            raise ValueError("Cada cena precisa de uma frase curta de narracao.")
        media.append(p)
    output = args.saida.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Escolha outro nome com --saida: {output}")
    voice = load_voice()
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        durations = []
        for i, scene in enumerate(scenes):
            duration = narrate(voice, scene["speech"], p / f"{i}.wav")
            if not 0.8 <= duration <= 12:
                raise ValueError(f"Cena {i+1}: use uma frase de 1 a 12 segundos.")
            durations.append(duration)
        if not 15 <= sum(durations) <= 30:
            print(f"Aviso: duracao {sum(durations):.1f}s fora da meta de 15-30s.")
        for i, (scene, source, duration) in enumerate(zip(scenes, media, durations)):
            print(f"Renderizando POV {i+1}/{len(scenes)}", flush=True)
            overlay(p / f"{i}.png", data.get("hook", "") if i == 0 else "",
                    scene.get("caption", scene["speech"]), i == len(scenes)-1)
            if source.suffix.lower() in STILLS:
                frames = math.ceil(duration * FPS)
                source_args = ["-i", str(source)]
                video = (f"[0:v]scale=1440:2560:force_original_aspect_ratio=increase,"
                         "crop=1440:2560,setsar=1,"
                         f"zoompan=z='1+0.035*on/{frames}':x='iw/2-iw/zoom/2':"
                         f"y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS}[bg]")
            else:
                source_args = ["-stream_loop", "-1", "-i", str(source)]
                video = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
                         f"crop={W}:{H},setsar=1,fps={FPS}[bg]")
            graph = video + ";[bg][1:v]overlay=0:0:format=auto[v]"
            run("ffmpeg", "-v", "error", "-y", "-filter_complex_threads", "2",
                *source_args, "-i", f"{i}.png", "-i", f"{i}.wav",
                "-filter_complex", graph, "-map", "[v]", "-map", "2:a:0",
                "-t", str(duration), "-c:v", "libx264", "-preset", "veryfast",
                "-threads", "2", "-crf", "23", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", f"{i}.mp4", cwd=p)
        (p / "concat.txt").write_text("".join(f"file '{i}.mp4'\n"
            for i in range(len(scenes))), encoding="utf-8")
        run("ffmpeg", "-v", "error", "-f", "concat", "-safe", "0",
            "-i", "concat.txt", "-c", "copy", "-movflags", "+faststart",
            str(output), cwd=p)
    print("Previa privada criada:", output)

if __name__ == "__main__":
    main()
