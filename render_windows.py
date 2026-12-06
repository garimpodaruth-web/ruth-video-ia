import os, pathlib, tempfile, subprocess, sys
# Reuse v2 without modifying the original source.
root = pathlib.Path(__file__).resolve().parent
fonts = pathlib.Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
source = (root / "render_v2.py").read_text(encoding="utf-8")
source = source.replace('"/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf"', repr(str(fonts))+' + ("/arialbd.ttf" if bold else "/arial.ttf")')
source = source.replace("scale=2160:3840", "scale=1440:2560").replace("s=1080x1920:fps=30", "s=720x1280:fps=25").replace("duration*30", "duration*25").replace('"-preset","fast"', '"-preset","veryfast","-threads","2"')
with tempfile.TemporaryDirectory() as tmp:
    script = pathlib.Path(tmp) / "render.py"
    script.write_text(source, encoding="utf-8")
    subprocess.run([sys.executable, str(script), *sys.argv[1:]], check=True)
