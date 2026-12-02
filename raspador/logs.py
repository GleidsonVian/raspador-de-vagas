"""Log em arquivo (UTF-8) com rotacao por tamanho: logs/raspador.log, raspador.log.1 ... raspador.log.N.

So grava quando `ativar()` foi chamado (painel e cacador.py fazem isso). Assim os testes nunca escrevem no log real.
"""
import threading
from datetime import datetime

from .config import BASE

ARQ = BASE / "logs" / "raspador.log"
MAX_BYTES = 1_000_000   # ~1 MB por arquivo
MANTER = 5              # raspador.log + 5 anteriores (~6 MB no maximo)
ATIVO = False
_L = threading.Lock()


def ativar() -> None:
    global ATIVO
    ATIVO = True


def _rotacionar() -> None:
    for i in range(MANTER, 0, -1):
        origem = ARQ if i == 1 else ARQ.with_name(f"{ARQ.name}.{i - 1}")
        destino = ARQ.with_name(f"{ARQ.name}.{i}")
        if origem.exists():
            destino.unlink(missing_ok=True)
            origem.rename(destino)


def escrever(linha: str) -> None:
    """Acrescenta uma linha (com a data) ao arquivo. Nunca levanta erro: log nao pode derrubar a busca."""
    if not ATIVO:
        return
    with _L:
        try:
            ARQ.parent.mkdir(parents=True, exist_ok=True)
            if ARQ.exists() and ARQ.stat().st_size >= MAX_BYTES:
                _rotacionar()
            with open(ARQ, "a", encoding="utf-8") as f:
                f.write(f"{datetime.now():%Y-%m-%d} {linha}\n")
        except OSError:
            pass


def ler(linhas: int = 300) -> list[str]:
    """Ultimas `linhas` linhas do log atual (le so o final do arquivo)."""
    try:
        with open(ARQ, "rb") as f:
            f.seek(0, 2)
            tam = f.tell()
            f.seek(max(0, tam - 400_000))
            bruto = f.read()
    except OSError:
        return []
    texto = bruto.decode("utf-8", errors="replace")
    return texto.splitlines()[-max(1, min(linhas, 2000)):]
