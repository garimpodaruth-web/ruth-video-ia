"""Private Windows preview. Do not publish: narration rights not yet validated."""
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro, EspeakConfig
from PIL import Image, ImageDraw, ImageFont

HOME = Path.home()
ROOT = Path(__file__).resolve().parent
ESPEAK = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "eSpeak NG"
os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = str(ESPEAK / "libespeak-ng.dll")
os.environ["ESPEAK_DATA_PATH"] = str(ESPEAK / "espeak-ng-data")

def load_voice():
    config = EspeakConfig(lib_path=str(ESPEAK / "libespeak-ng.dll"),
                          data_path=str(ESPEAK / "espeak-ng-data"))
    k = Kokoro(str(HOME / "kokoro-v1.0.onnx"), str(HOME / "voices-v1.0.bin"),
               espeak_config=config)
    original = k.sess.run
    def fixed_run(outputs, inputs):
        return original(outputs, dict(inputs, speed=np.array([1.1], dtype=np.float32)))
    k.sess.run = fixed_run
    return k

def narrate(k, text, output):
    audio, rate = k.create(text, voice="pf_dora", speed=1.1, lang="pt-br")
    sf.write(str(output), audio, rate, subtype="PCM_16")
    return len(audio) / rate

def run(*args, cwd=None):
    subprocess.run(args, check=True, cwd=cwd)

def main():
    k = load_voice()
    output = ROOT / "saida" / "teste_privado.mp4"
    output.parent.mkdir(exist_ok=True)
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    scenes = [
        ("O seu novo garimpo!", "Meninas, olha só! O Garimpo da Ruth chegou para trazer ideias práticas para o seu dia."),
        ("Praticidade e economia", "Aqui você encontra sugestões de organização, beleza e utilidades para facilitar a sua rotina."),
        ("Vem garimpar comigo", "Siga o Garimpo da Ruth e acompanhe nossas dicas. Compare os preços antes de comprar."),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        for i, (title, speech) in enumerate(scenes):
            duration = narrate(k, speech, p / f"{i}.wav")
            img = Image.new("RGB", (720, 1280), "#FFF8F1")
            d = ImageDraw.Draw(img)
            def center(text, y, size, color, bold=False, width=600):
                while size > 18:
                    f = ImageFont.truetype(str(fonts / ("arialbd.ttf" if bold else "arial.ttf")), size)
                    lines = []
                    line = ""
                    for word in text.split():
                        candidate = (line + " " + word).strip()
                        if line and d.textlength(candidate, font=f) > width:
                            lines.append(line)
                            line = word
                        else:
                            line = candidate
                    lines.append(line)
                    if len(lines) <= 5:
                        break
                    size -= 2
                for line in lines:
                    d.text((360, y), line, font=f, fill=color, anchor="mt")
                    y += int(size * 1.25)
            d.rounded_rectangle((50, 75, 670, 155), 40, fill="#D98DA5")
            center("GARIMPO DA RUTH", 97, 34, "#69483E", True)
            center(title, 240, 52, "#69483E", True)
            d.rounded_rectangle((75, 440, 645, 760), 45, fill="#EAD9C5")
            center("ACHADINHOS", 550, 52, "#69483E", True)
            d.rounded_rectangle((55, 830, 665, 1110), 25, fill="#69483E")
            center(speech, 865, 38, "#FFF8F1", width=545)
            center("TESTE PRIVADO - NAO PUBLICAR", 1175, 25, "#69483E", True)
            img.save(p / f"{i}.png")
            print(f"Renderizando cena {i+1}/{len(scenes)}...", flush=True)
            vf = f"fade=t=in:st=0:d=0.15,fade=t=out:st={max(0,duration-0.15)}:d=0.15"
            run("ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "25",
                "-i", f"{i}.png", "-i", f"{i}.wav", "-vf", vf, "-t", str(duration),
                "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "23",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2",
                f"{i}.mp4", cwd=p)
        (p / "concat.txt").write_text("".join(f"file '{i}.mp4'\n" for i in range(len(scenes))), encoding="utf-8")
        run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
            "-i", "concat.txt", "-c", "copy", "-movflags", "+faststart", str(output), cwd=p)
    print("Video de teste criado:", output)

if __name__ == "__main__":
    main()
