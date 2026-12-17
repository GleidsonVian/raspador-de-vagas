"""Importa vagas lidas dos e-mails de alerta (LinkedIn/Glassdoor) para o banco, sem tocar nos sites.

O e-mail so traz titulo, empresa e local (sem descricao), entao a nota usa so o titulo. As vagas entram com a fonte
original (linkedin/glassdoor), passam pelo mesmo pontuador e so as que tem sinal de RPA/automacao no titulo (nota > 0, ja que sem descricao a nota minima nao e atingivel) sao gravadas. Quem LE a caixa de e-mail
e entrega o JSON e outra etapa; este modulo so recebe a lista:

    python -m raspador.importar_emails arquivo.json

Formato: [{"fonte": "linkedin"|"glassdoor", "id": "4501187771", "titulo": "...", "empresa": "...", "local": "Remoto"}]
"""
import json
import sys

from . import banco, config, dedup
from .runner import _avaliar

NOTA = "Vaga vinda de alerta por e-mail: sem descrição. A nota considera só o título; abra o link para ler os requisitos."


def _montar(item: dict) -> dict | None:
    fonte = (item.get("fonte") or "").lower()
    jid = str(item.get("id") or "").strip()
    if fonte not in ("linkedin", "glassdoor") or not jid.isdigit() or not item.get("titulo"):
        return None
    if fonte == "linkedin":
        vid, link = f"li:{jid}", f"https://www.linkedin.com/jobs/view/{jid}/"
    else:
        vid, link = jid, f"https://www.glassdoor.com.br/job-listing/j.htm?jl={jid}"
    return {"id": vid, "fonte": fonte, "titulo": item["titulo"].strip(), "empresa": (item.get("empresa") or "").strip(),
            "local": item.get("local") or "Remoto", "link": link, "descricao": NOTA, "termo": "e-mail", "nota": None,
            "idade_dias": None, "easy": 0}


def importar(itens: list[dict], cfg: dict | None = None, con=None) -> dict:
    """Retorna {'lidas', 'invalidas', 'conhecidas', 'irrelevantes', 'gravadas', 'ids'} ('ids' = as gravadas)."""
    cfg = cfg or config.carregar()
    proprio = con is None
    con = con or banco.conectar()
    r = {"lidas": len(itens), "invalidas": 0, "conhecidas": 0, "irrelevantes": 0, "gravadas": 0, "ids": []}
    try:
        chaves = dedup.carregar_chaves(con)
        for item in itens:
            v = _montar(item)
            if v is None:
                r["invalidas"] += 1
                continue
            k = dedup.chave_vaga(v["titulo"], v["empresa"])
            if banco.ja_conhecida(con, v["id"]) or (dedup._valida(k) and k in chaves):
                r["conhecidas"] += 1
                continue
            _avaliar(cfg, v)
            # sem descricao a nota nunca chega a pontuacao_minima: basta o TITULO ter sinal de RPA/automacao (score > 0)
            if v["score"] <= 0:
                r["irrelevantes"] += 1
                continue
            banco.inserir(con, v)
            if dedup._valida(k):
                chaves[k] = v["id"]
            r["gravadas"] += 1
            r["ids"].append(v["id"])
    finally:
        if proprio:
            con.close()
    return r


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("uso: python -m raspador.importar_emails arquivo.json")
        return 2
    with open(argv[0], encoding="utf-8") as f:
        res = importar(json.load(f))
    print({k: v for k, v in res.items() if k != "ids"})
    for i in res["ids"]:
        print("  +", i)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
