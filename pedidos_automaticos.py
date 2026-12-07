"""Offline image-to-order bridge. Private previews only; no visual inference."""
import json
import re
from pathlib import Path
from importar_flow import IMAGE
from catalogo_visual import catalog, inspect_images, script_for

def prepare(src, seen, log):
    rows = catalog()
    for folder in sorted(src.iterdir()):
        if not folder.is_dir():
            continue
        match = re.fullmatch(r"(TT|SH|AMZ)-([0-9]{8})-([0-9]+)\s+-\s+(.+)", folder.name)
        if not match:
            continue
        # Never replace an existing manual order or mix independent exports.
        if any(folder.glob("*.json")):
            continue
        images = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE)
        if not images:
            continue
        try:
            snap = tuple((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in images)
            if seen.get(folder) != snap:
                seen[folder] = snap
                continue
            original_images = images[:]
            quality = inspect_images(images)
            images = [folder / q["file"] for q in quality]
            if not images:
                continue
            key = "-".join(match.groups()[:3])
            row = rows.get(key, {})
            # Fail closed for new automatic orders until actual references are reviewed.
            if row.get("visual_status") != "compatível":
                log.info("Aguardando analise visual: %s", key)
                continue
            try:
                evidence = json.loads(row.get("visual_files","[]"))
                expected = {x["file"]: x["size"] for x in evidence}
                actual = {p.name: p.stat().st_size for p in original_images}
                speech_verified = json.loads(row.get("visual_roteiro","[]"))
                if not expected or expected != actual or len(evidence) != len(expected):
                    log.warning("Referencias alteradas: %s", key)
                    continue
                if not isinstance(speech_verified,list) or len(speech_verified)!=6 or not all(isinstance(x,str) and x.strip() for x in speech_verified):
                    log.warning("Roteiro visual invalido: %s",key)
                    continue
            except (ValueError,TypeError,KeyError):
                log.warning("Analise visual invalida: %s",key)
                continue
            name = row.get("nome") or match.group(4).strip()
            # Folder name is the only trusted product metadata offline.
            # No claims about features, brand, discounts or personal experience.
            speech = [
                "Olha só esse achadinho!",
                "Conheça os detalhes deste produto.",
                "Veja as imagens do anúncio.",
                "Confira se combina com sua rotina.",
                "Compare as informações antes de escolher.",
                "Gostou? Confira os detalhes."
            ]
            if row:
                speech = speech_verified
            scenes = []
            for i, line in enumerate(speech):
                index = round(i * (len(images)-1) / 5)
                scenes.append(dict(ordem=i+1, titulo="Cena "+str(i+1),
                    duracaoSegundos=3 if i%2==0 else 4,
                    arquivoImagem=images[index].name, arquivoVideo=None,
                    falaPublicitaria=line, legenda=line, palavrasDestaque=[]))
            data = dict(studio="Ruth Video IA", empresa="Garimpo da Ruth",
                narracaoFeminina="Dora", produto=dict(nome=name,categoria=row.get("categoria",""),
                estiloVisual="Previa privada com imagens originais",linkProduto=row.get("linkProduto",""),linkAfiliado=row.get("linkAfiliado",""),
                descricao="",beneficios=""), cenas=scenes,
                status="previa_privada", origem="imagens fornecidas pela usuaria",
                autorizacao_comercial="nao verificada", publicacao="proibida",
                analise_visual="referencias revisadas pela Ruth IA; correspondencia por nome e tamanho",
                prompt_pov=row.get("visual_prompt_pov",""),
                observacoes_visuais=row.get("visual_observacoes",""),
                qualidade_imagens=quality, catalogo_id=key, dados_catalogo=row,
                licenca_declarada=row.get("licenca_declarada",""),
                pedido_automatico=True)
            if snap != tuple((p.name,p.stat().st_size,p.stat().st_mtime_ns) for p in original_images):
                continue
            target = folder / "pedido_auto.json"
            # Exclusive create; no overwrite of a concurrent request.
            with target.open("x",encoding="utf-8") as f:
                json.dump(data,f,ensure_ascii=False,indent=2)
            log.info("Pedido privado automatico criado: %s", folder.name)
        except Exception:
            log.exception("Falha ao preparar imagens: %s", folder.name)
