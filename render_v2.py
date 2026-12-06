"""Animated local renderer. Requires licensed narration WAV per scene."""
import argparse, json, pathlib, subprocess, tempfile, wave
from PIL import Image, ImageDraw, ImageFont, ImageOps

def run(*args):
    subprocess.run(args, check=True)

def render(data, output):
    output=pathlib.Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    scenes=data["scenes"]
    if not 1<=len(scenes)<=8: raise ValueError("1–8 scenes required")
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); clips=[]
        for i,s in enumerate(scenes):
            if not s.get("rights_confirmed"): raise ValueError("Confirm media and narration rights")
            audio=pathlib.Path(s["audio"])
            with wave.open(str(audio)) as w: duration=w.getnframes()/w.getframerate()
            if not 1<=duration<=15: raise ValueError("Scene audio must be 1–15 seconds")
            img=Image.new("RGB",(1080,1920),"#FFF8F1"); d=ImageDraw.Draw(img)
            def label(txt,box,size,color,bold=False):
                fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf"
                x,y,r,b=box
                while size>=24:
                    f=ImageFont.truetype(fontpath,size); lines=[]; line=""
                    for word in txt.split():
                        candidate=(line+" "+word).strip()
                        if f.getlength(candidate)>r-x and line: lines.append(line); line=word
                        else: line=candidate
                    lines.append(line)
                    if len(lines)*size*1.25<=b-y and all(f.getlength(l)<=r-x for l in lines): break
                    size-=2
                else: raise ValueError("Text too long")
                for l in lines:
                    d.text(((x+r)//2,y),l,font=f,fill=color,anchor="mt"); y+=int(size*1.25)
            d.rounded_rectangle((80,100,920,210),55,fill="#D98DA5")
            label("GARIMPO DA RUTH",(100,130,900,200),44,"#69483E",True)
            label(s["title"],(90,260,940,480),72,"#69483E",True)
            d.rounded_rectangle((80,500,940,1250),45,fill="#EAD9C5")
            if s.get("image"):
                with Image.open(s["image"]) as source:
                    photo=ImageOps.contain(source.convert("RGB"),(810,700))
                img.paste(photo,(510-photo.width//2,875-photo.height//2))
            else: label("DEMONSTRAÇÃO",(120,800,900,1000),60,"#69483E",True)
            d.rounded_rectangle((80,1300,940,1580),35,fill="#69483E")
            label(s["speech"],(110,1330,910,1550),52,"#FFF8F1")
            label(data.get("disclosure","Publicidade • link de afiliado"),(90,1620,930,1740),36,"#69483E")
            png=p/f"{i}.png"; img.save(png)
            clip=p/f"{i}.mp4"; frames=int(duration*30+0.999)
            vf=f"scale=2160:3840,zoompan=z='1+0.025*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30,fade=t=in:st=0:d=0.15,fade=t=out:st={max(0,duration-0.15)}:d=0.15"
            run("ffmpeg","-v","error","-y","-i",str(png),"-i",str(audio),"-vf",vf,"-t",str(duration),"-c:v","libx264","-preset","fast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2",str(clip))
            clips.append(clip)
        manifest=p/"concat.txt"; manifest.write_text("".join(f"file '{c}'\n" for c in clips))
        run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(manifest),"-c","copy","-movflags","+faststart",str(output))

if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("input"); a.add_argument("output"); args=a.parse_args()
    render(json.loads(pathlib.Path(args.input).read_text(encoding="utf-8")),args.output)
