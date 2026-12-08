"""Execucoes interrompidas, aviso de busca atrasada e log em arquivo com rotacao (offline)."""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from raspador import banco, config, logs, runner, servidor  # noqa: E402
from test_correcoes import BancoTemp, bloquear_navegador, liberar_navegador  # noqa: E402


def setUpModule():
    bloquear_navegador()


def tearDownModule():
    liberar_navegador()


class TestOrfas(BancoTemp):
    def test_encerra_so_as_que_estao_em_andamento(self):
        self.con.execute("INSERT INTO execucoes(fonte,inicio,termos) VALUES('gupy','2026-11-27T09:09:36',4)")
        self.con.execute("INSERT INTO execucoes(fonte,inicio,fim,termos,erro) VALUES('gupy','2026-11-28T09:00:00','2026-11-28T09:01:00',4,NULL)")
        self.con.commit()
        self.assertEqual(banco.encerrar_orfas(self.con), 1)
        r = self.con.execute("SELECT * FROM execucoes ORDER BY id").fetchall()
        self.assertIn("interrompida", r[0]["erro"])
        self.assertEqual(r[0]["fim"], r[0]["inicio"])         # nao inventa uma duracao
        self.assertIsNone(r[1]["erro"])
        self.assertEqual(banco.encerrar_orfas(self.con), 0)   # idempotente


class TestAtraso(BancoTemp):
    def _atraso(self, rodando=False):
        with mock.patch.object(runner, "ESTADO", {**runner.ESTADO, "rodando": rodando}):
            return servidor.atraso()

    def test_sem_historico_nao_avisa(self):
        self.assertFalse(self._atraso()["atrasado"])

    def test_avisa_quando_passou_do_limite_e_nao_ha_busca_rodando(self):
        velho = (datetime.now() - timedelta(hours=40)).isoformat(timespec="seconds")
        self.con.execute("INSERT INTO execucoes(fonte,inicio,fim,termos) VALUES('gupy',?,?,1)", (velho, velho))
        self.con.commit()
        a = self._atraso()
        self.assertTrue(a["atrasado"])
        self.assertGreaterEqual(a["horas"], 40)
        self.assertFalse(self._atraso(rodando=True)["atrasado"])     # busca em andamento: nao ha atraso

    def test_execucao_recente_nao_avisa(self):
        agora = banco.agora()
        self.con.execute("INSERT INTO execucoes(fonte,inicio,fim,termos) VALUES('gupy',?,?,1)", (agora, agora))
        self.con.commit()
        self.assertFalse(self._atraso()["atrasado"])


class TestLogs(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self._antes = (logs.ARQ, logs.ATIVO, logs.MAX_BYTES)
        logs.ARQ = Path(self._dir.name) / "logs" / "raspador.log"

    def tearDown(self):
        logs.ARQ, logs.ATIVO, logs.MAX_BYTES = self._antes
        self._dir.cleanup()

    def test_desativado_nao_escreve_nada(self):
        logs.ATIVO = False
        logs.escrever("x")
        self.assertFalse(logs.ARQ.exists())

    def test_grava_em_utf8_com_data_e_le_o_final(self):
        logs.ATIVO = True
        logs.escrever("[Gupy] busca: automação")
        self.assertIn("automação", logs.ARQ.read_text(encoding="utf-8"))
        self.assertRegex(logs.ler()[-1], r"^\d{4}-\d{2}-\d{2} .*automação")

    def test_rotaciona_ao_passar_do_tamanho_e_mantem_poucos_arquivos(self):
        logs.ATIVO, logs.MAX_BYTES = True, 200
        for i in range(60):
            logs.escrever(f"linha numero {i} " + "x" * 40)
        arquivos = sorted(p.name for p in logs.ARQ.parent.iterdir())
        self.assertIn("raspador.log.1", arquivos)
        self.assertLessEqual(len(arquivos), logs.MANTER + 1)

    def test_runner_log_vai_para_o_arquivo_quando_ativo(self):
        logs.ATIVO = True
        runner._log("teste de integracao", eco=False)
        self.assertIn("teste de integracao", "\n".join(logs.ler()))


if __name__ == "__main__":
    unittest.main()


class TestSintaxeDoPainel(unittest.TestCase):
    def test_javascript_do_painel_nao_tem_erro_de_sintaxe(self):
        import re
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node nao instalado")
        html = (RAIZ / "raspador" / "web" / "index.html").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as d:
            js = Path(d) / "painel.js"
            js.write_text(re.findall(r"<script>(.*?)</script>", html, re.S)[-1], encoding="utf-8")
            r = subprocess.run([node, "--check", str(js)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:400])


class TestAlertasDeFonte(unittest.TestCase):
    def test_glassdoor_uma_pagina_sem_parser_nao_alarma_mas_muitas_sim(self):
        from raspador.fontes.glassdoor import Glassdoor
        g = Glassdoor.__new__(Glassdoor)
        g.buscas, g.sem_parser = 27, ["uma"]
        self.assertEqual(g.avisos, [])                       # 1 de 27: pagina isolada
        g.sem_parser = [str(i) for i in range(12)]
        self.assertIn("12 de 27", g.avisos[0])               # 12 de 27: layout provavelmente mudou
        g.buscas, g.sem_parser = 0, []
        self.assertEqual(g.avisos, [])

    def test_gupy_nao_alerta_por_buscas_vazias_mas_alerta_se_nada_foi_lido(self):
        from raspador.fontes.gupy import Gupy
        self.assertFalse(Gupy.ALERTAR_BUSCAS_VAZIAS)
        self.assertIsNone(runner._alertas(list("x" * 27), 24, 0, 0, 0, []))                 # como o runner chama (vazias=0)
        self.assertIn("nenhuma vaga lida", runner._alertas(list("x" * 27), 0, 0, 0, 0, []))
