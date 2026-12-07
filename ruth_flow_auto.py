"""Prepare Flow jobs offline. No browser login, generation, purchase or publication."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

PROJECT="https://flow.google.com/project/a5432271-8cf3-4f45-8b1f-9d5e0c8bdcbe/tool/9e42a3a0-cfff-4a8e-92bd-7de6e2b508b4"
EXPIRY=datetime(2026,12,27,12,40,tzinfo=timezone(timedelta(hours=-3)))

def budget(now, balance, cost, today, total, history_verified=False):
    """Advisory gate only; numbers must come from verified Flow history."""
    if not history_verified or now.tzinfo is None or now>=EXPIRY:
        return False
    if any(type(x) is not int or x<0 for x in (balance,cost,today,total)):
        return False
    return 0<cost<=6 and today+cost<=6 and total+cost<=126 and balance-cost>=67

def prepare(row):
    if row.get("visual_status")!="compatível":
        raise ValueError("Referencias ainda nao aprovadas")
    prompt=row.get("visual_prompt_pov","").strip()
    refs=json.loads(row.get("visual_files","[]"))
    if not prompt or not refs:
        raise ValueError("Prompt ou referencias ausentes")
    return dict(id=row["id"],produto=row["nome"],projeto=PROJECT,
        prompt=prompt,referencias=refs,saida="POV_PREMIUM.mp4",
        status="aguardando_operacao_autorizada",geracao_automatica=False,
        publicacao=False,limite_diario=6,reserva=67,
        instrucao="Confirmar saldo, custo por geracao, quantidade 1 e historico; nao repetir.")

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("id")
    p.add_argument("--catalogo",type=Path,default=Path(__file__).with_name("catalogo_cache.json"))
    a=p.parse_args()
    rows=json.loads(a.catalogo.read_text(encoding="utf-8"))["products"]
    row=next(r for r in rows if r["id"]==a.id)
    print(json.dumps(prepare(row),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
