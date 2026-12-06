"""Ruth Video IA: local renderer, no external APIs or publishing."""
import argparse, json, pathlib, subprocess, tempfile, textwrap
from PIL import Image, ImageDraw, ImageFont

def run(*args):
    subprocess.run(args, check=True)

def render(data, output):
    output = pathlib.Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    scenes = data["scenes"]
    if not 1 <= len(scenes) <= 8:
        raise ValueError("Use 1 a 8 cenas")
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp)
        clips = []
        for i, scene in enumerate(scenes):
            img = Image.new("RGB", (1080,1920), "#FFF8F1")
            d = ImageDraw.Draw(img)
            def center(text,y,size,color="#69483E",heavy=False):
                f = ImageFont.truetype(bold if heavy else font,size)
                for line in textwrap.wrap(text, width=max(12,int(1500/size))):
                    d.text((540,y),line,font=f,fill=color,anchor="mt")
                    y += int(size*1.3)
            d.rectangle((0,0,1080,220),fill="#D98DA5")
            center("GARIMPO DA RUTH",85,54,heavy=True)
            center(scene["title"],270,64,heavy=True)
            if scene.get("image"):
                photo = Image.open(scene["image"]).convert("RGB")
                photo.thumbnail((900,850))
                img.paste(photo,((1080-photo.width)//2,520+(850-photo.height)//2))
            else:
                d.rounded_rectangle((100,520,980,1370),radius=50,fill="#EAD9C5")
                center("DEMONSTRAÇÃO",880,64,heavy=True)
            d.rounded_rectangle((65,1410,1015,1730),radius=35,fill="#69483E")
            center(scene["speech"],1450,48,"#FFF8F1")
            center("Garimpo da Ruth",1780,40,heavy=True)
            center(data.get("disclosure","Conteúdo demonstrativo"),1840,30)
            png=p/f"{i}.png"; wav=p/f"{i}.wav"; clip=p/f"{i}.mp4"
            img.save(png)
            run("espeak","-v","pt-br+f3","-s","145","-w",str(wav),scene["speech"])
            run("ffmpeg","-v","error","-y","-loop","1","-framerate","25","-i",str(png),"-i",str(wav),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-shortest",str(clip))
            clips.append(clip)
        manifest=p/"concat.txt"
        manifest.write_text("".join("file '"+str(c)+"'\n" for c in clips))
        run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(manifest),"-c","copy","-movflags","+faststart",str(output))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("input"); parser.add_argument("output")
    args=parser.parse_args()
    render(json.loads(pathlib.Path(args.input).read_text(encoding="utf-8")),args.output)
