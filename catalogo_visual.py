"""Offline catalog matching and image quality checks; no semantic recognition."""
import json
from pathlib import Path
from PIL import Image, ImageOps, ImageStat

def catalog():
    from sincronizar_catalogo import validate
    root = Path(__file__).parent
    try:
        data = validate((root / "catalogo_cache.json").read_bytes())
    except (OSError, ValueError, TypeError, AttributeError):
        data = validate((root / "catalogo_ruth.json").read_bytes())
    result = {}
    for row in data["products"]:
        key = row["id"]
        if key in result:
            raise ValueError("ID duplicado no catalogo: " + key)
        result[key] = row
    return result

def inspect_images(paths):
    results = []
    seen = set()
    import hashlib
    for p in paths:
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im)
            w, h = im.size
            gray = im.convert("L")
            gray.thumbnail((256,256))
            contrast = ImageStat.Stat(gray).stddev[0]
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            results.append(dict(file=p.name,width=w,height=h,contrast=round(contrast,2),
                low_resolution=min(w,h)<480,low_contrast=contrast<12))
    # Keep original order; no claim to recognize packaging or objects.
    return results

def script_for(row):
    category = row.get("categoria","").casefold()
    if category == "beleza":
        hook,context = "Procurando um achadinho de beleza?", "Confira se combina com seus cuidados."
    elif category == "decoração":
        hook,context = "Quer renovar a decoração?", "Imagine esse item no seu ambiente."
    elif category == "cozinha":
        hook,context = "Olha esse achadinho de cozinha!", "Veja se combina com sua rotina."
    elif category == "organização":
        hook,context = "Procurando ideias de organização?", "Confira se atende às suas necessidades."
    else:
        hook,context = "Olha só esse achadinho!", "Veja se combina com sua rotina."
    # No claims extracted from unverified ad data.
    return [hook,"Conheça este produto.","Veja os detalhes nas imagens.",context,
            "Confira as informações do anúncio.","Gostou? Confira os detalhes."]
