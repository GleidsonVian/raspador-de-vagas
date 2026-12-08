"""Trampos.co: vagas de tecnologia/dados/projetos com trabalho remoto (API JSON publica do proprio site).

O site e focado em marketing e midia: de ~150 vagas abertas, so ~10 sao de tecnologia. Entao esta fonte e pequena de
proposito. Como a API de listagem ignora filtros (busca por texto, categoria e remoto nao funcionam), o raspador:
  1. le as paginas da listagem (poucas requisicoes, com pausa);
  2. fica so com as categorias de interesse (`categorias`, padrao ti/dados/projetos) e descarta as hibridas;
  3. abre o detalhe dessas poucas vagas, que traz `home_office`, descricao, requisitos, regime e salario, e so devolve
     as remotas.
Por isso os "termos" desta fonte nao filtram nada: use um termo so (`"todas"`), que e o padrao.

Seguranca: ritmo lento, e se o site responder 429 a fonte e abandonada na hora e entra em pausa (sem retry).
"""
import random
import time
from datetime import datetime, timezone

import requests

from ..pontuacao import pontuar
from ..texto import html_para_texto

BASE = "https://trampos.co"
API = f"{BASE}/api/v2/opportunities"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}
CATEGORIAS_PADRAO = ("ti", "dados", "projetos")


def _idade_dias(iso: str | None) -> int | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso)
        agora = datetime.now(dt.tzinfo or timezone.utc)
        return max(0, (agora - dt).days)
    except ValueError:
        return None


def _texto(bloco) -> str:
    return html_para_texto(bloco) if bloco else ""


def tipo_contrato(regime: str | None) -> str:
    """'PREST. DE SERVIÇO' = PJ; o resto o algoritmo deduz do texto."""
    r = (regime or "").lower()
    if "prest" in r or r.strip() == "pj":
        return "PJ"
    return "CLT" if r.strip() == "clt" else ""


def montar_descricao(d: dict) -> str:
    """Descricao + requisitos + diferenciais em secoes que o algoritmo de match entende (Requisitos 100%, Diferenciais 30%)."""
    partes = []
    if d.get("salary") and "divulgada" not in d["salary"].lower():
        partes.append(f"Salário: {d['salary']}")
    if d.get("regime"):
        partes.append(f"Regime: {d['regime']}")
    partes.append(_texto(d.get("description")))
    if d.get("prerequisite"):
        partes.append("Requisitos:\n" + _texto(d["prerequisite"]))
    if d.get("desirable"):
        partes.append("Diferenciais:\n" + _texto(d["desirable"]))
    return "\n\n".join(p for p in partes if p).strip()


class Trampos:
    NOME = "trampos"
    ROTULO = "Trampos"
    # uma listagem sem vagas de tecnologia remotas e normal, nao e sinal de layout mudado
    ALERTAR_BUSCAS_VAZIAS = False

    def __init__(self, cfg: dict, log, parar, **_):
        self.cfg, self.log, self.parar = cfg, log, parar
        fc = cfg.get("fontes", {}).get("trampos", {})
        self.categorias = set(fc.get("categorias", CATEGORIAS_PADRAO))
        self.max_paginas = fc.get("max_paginas", 15)
        self.pausa = fc.get("pausa_busca_seg", [1.5, 3.0])
        self.avisos: list[str] = []
        self._descricoes: dict[str, str] = {}

    def __enter__(self):
        self.s = requests.Session()
        self.s.headers.update(HEADERS)
        return self

    def __exit__(self, *exc):
        self.s.close()

    def _get(self, url: str, params: dict | None = None):
        from . import Bloqueio

        r = self.s.get(url, params=params, timeout=25)
        if r.status_code == 429:
            ra = r.headers.get("Retry-After", "")
            raise Bloqueio("Trampos limitou o acesso (HTTP 429)", int(ra) if ra.isdigit() else None)
        return r

    def _parar(self) -> bool:
        return bool(self.parar and self.parar.is_set())

    def _listar(self) -> list[dict]:
        itens, vistos, total_pag = [], set(), self.max_paginas
        pag = 1
        while pag <= min(total_pag, self.max_paginas) and not self._parar():
            r = self._get(API, {"page": pag})
            if not r.ok:
                self.avisos.append(f"Trampos retornou HTTP {r.status_code}")
                break
            try:
                dados = r.json()
            except ValueError:
                self.avisos.append("Trampos nao retornou JSON valido")
                break
            total_pag = (dados.get("pagination") or {}).get("total_pages") or total_pag
            for it in dados.get("opportunities") or []:
                if it.get("id") not in vistos:
                    vistos.add(it.get("id"))
                    itens.append(it)
            pag += 1
            time.sleep(random.uniform(*self.pausa))
        return itens

    def buscar(self, termo: str) -> list[dict]:
        candidatas = [it for it in self._listar()
                      if it.get("category_slug") in self.categorias and not it.get("hybrid")
                      and it.get("type_slug") != "banco-talentos"]
        vagas = []
        for it in candidatas:
            if self._parar():
                break
            if pontuar(self.cfg, it.get("name") or "", "") is None:   # titulo bloqueado (presencial, estagio...)
                continue
            r = self._get(f"{API}/{it['id']}")
            time.sleep(random.uniform(*self.pausa))
            if not r.ok:
                continue
            try:
                d = r.json().get("opportunity") or {}
            except ValueError:
                continue
            if not d.get("home_office"):    # a listagem nao traz isso: so o detalhe diz se e remota
                continue
            jid = f"trampos:{d['id']}"
            empresa = ((d.get("company") or {}).get("name") or d.get("custom_company_name") or "").strip()
            desc = montar_descricao(d)
            self._descricoes[jid] = desc
            vagas.append({
                "id": jid, "titulo": (d.get("name") or "").strip(), "empresa": empresa, "nota": None,
                "idade_dias": _idade_dias(d.get("published_at")), "local": "Remoto", "easy": 0,
                "link": d.get("url") or f"{BASE}/oportunidades/{d['id']}", "descricao": desc,
                "tipo_raw": tipo_contrato(d.get("regime")),
            })
        return vagas

    def vale_descricao(self, v: dict) -> str:
        return "nao" if pontuar(self.cfg, v["titulo"], "") is None else "sim"

    def descricao(self, v: dict) -> str:
        return self._descricoes.get(v["id"], v.get("descricao", ""))
