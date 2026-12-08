"""Fonte Trampos (offline: a sessao HTTP e falsa, nunca acessa o site)."""
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from raspador import config, runner  # noqa: E402
from raspador.fontes import FONTES, Bloqueio  # noqa: E402
from raspador.fontes.trampos import Trampos, montar_descricao, tipo_contrato  # noqa: E402
from test_correcoes import SessaoFalsa, bloquear_navegador, liberar_navegador  # noqa: E402


def setUpModule():
    bloquear_navegador()


def tearDownModule():
    liberar_navegador()


class R:
    def __init__(self, status=200, corpo=None, headers=None):
        self.status_code, self._corpo, self.headers = status, corpo, headers or {}

    @property
    def ok(self):
        return self.status_code < 400

    def json(self):
        if self._corpo is None:
            raise ValueError("sem json")
        return self._corpo


def item(i, cat="ti", hibrida=False, nome="Analista de Automação RPA", tipo="emprego"):
    return {"id": i, "name": nome, "category_slug": cat, "hybrid": hibrida, "type_slug": tipo}


def detalhe(i, remoto=True, **kw):
    d = {"id": i, "name": f"Vaga {i} RPA Python", "home_office": remoto, "regime": "PREST. DE SERVIÇO", "salary": "R$ 7.000 a R$ 8.000",
         "company": {"name": "Acme"}, "published_at": "2026-12-07T10:00:00.000-03:00", "url": f"https://trampos.co/oportunidades/{i}",
         "description": "<p>Automatizar processos.</p>", "prerequisite": "<ul><li>Python</li></ul>", "desirable": "<p>n8n</p>"}
    d.update(kw)
    return {"opportunity": d}


def fonte(respostas):
    cfg = config.carregar()
    f = Trampos(cfg, lambda *_: None, threading.Event())
    f.s = SessaoFalsa(respostas)
    f.pausa = [0, 0]
    return f


class TestTrampos(unittest.TestCase):
    def test_registrada_e_nao_usa_navegador(self):
        self.assertIn("trampos", FONTES)
        self.assertFalse(getattr(Trampos, "usa_navegador", lambda cfg: False)(config.carregar()))

    def test_so_devolve_vagas_de_ti_nao_hibridas_e_remotas(self):
        lista = {"opportunities": [item(1), item(2, hibrida=True), item(3, cat="marketing"), item(4), item(5, tipo="banco-talentos")],
                 "pagination": {"total_pages": 1}}

        def resp(url, n):
            if url.endswith("/opportunities"):
                return R(200, lista)
            return R(200, detalhe(int(url.rsplit("/", 1)[1]), remoto=url.endswith("/1")))   # so a 1 e remota
        with mock.patch("time.sleep"):
            vagas = fonte(resp).buscar("todas")
        self.assertEqual([v["id"] for v in vagas], ["trampos:1"])
        v = vagas[0]
        self.assertEqual((v["empresa"], v["local"], v["tipo_raw"]), ("Acme", "Remoto", "PJ"))
        self.assertIn("Requisitos:\nPython", v["descricao"])
        self.assertIn("Diferenciais:\nn8n", v["descricao"])
        self.assertIn("Salário: R$ 7.000 a R$ 8.000", v["descricao"])

    def test_titulo_bloqueado_nao_gasta_requisicao_de_detalhe(self):
        lista = {"opportunities": [item(9, nome="Analista de Automação Presencial")], "pagination": {"total_pages": 1}}
        f = fonte(lambda url, n: R(200, lista))
        with mock.patch("time.sleep"):
            self.assertEqual(f.buscar("todas"), [])
        self.assertEqual(len(f.s.urls), 1)                  # so a listagem

    def test_429_para_na_hora_sem_retry(self):
        f = fonte(R(429, headers={"Retry-After": "90"}))
        with mock.patch("time.sleep") as dorme:
            with self.assertRaises(Bloqueio) as cm:
                f.buscar("todas")
        self.assertEqual(len(f.s.urls), 1)
        self.assertEqual(dorme.call_count, 0)
        self.assertEqual(cm.exception.retry_after, 90)

    def test_resposta_sem_json_vira_aviso(self):
        f = fonte(R(200, None))
        with mock.patch("time.sleep"):
            self.assertEqual(f.buscar("todas"), [])
        self.assertTrue(f.avisos)

    def test_regime_e_descricao(self):
        self.assertEqual(tipo_contrato("PREST. DE SERVIÇO"), "PJ")
        self.assertEqual(tipo_contrato("CLT"), "CLT")
        self.assertEqual(tipo_contrato("Estágio"), "")
        d = montar_descricao({"salary": "NÃO DIVULGADA", "description": "x"})
        self.assertNotIn("Salário", d)                      # "nao divulgada" nao vira salario

    def test_termos_da_fonte_vem_do_config(self):
        self.assertEqual(runner.termos_da_fonte(config.carregar(), "trampos"), ["todas"])


if __name__ == "__main__":
    unittest.main()
