"""Importador de vagas lidas de e-mails de alerta (banco em memoria, nunca toca o vagas.db real)."""
import sqlite3
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from raspador import config, importar_emails  # noqa: E402


def banco_mem():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.execute(
        "CREATE TABLE vagas(id TEXT PRIMARY KEY, fonte, titulo, empresa, nota, idade_dias, local, easy, link, termo, score,"
        " descricao, visto_em, match, motivo, status, excluida, contrato, salario, tipo_raw, duplicada_de)")
    return con


def vaga(i, titulo, fonte="linkedin", empresa="Acme"):
    return {"fonte": fonte, "id": str(i), "titulo": titulo, "empresa": empresa}


class ImportarEmails(unittest.TestCase):
    def setUp(self):
        self.cfg = config.carregar()
        self.con = banco_mem()

    def rodar(self, itens):
        return importar_emails.importar(itens, cfg=self.cfg, con=self.con)

    def test_grava_titulo_com_sinal_de_rpa_mesmo_sem_descricao(self):
        r = self.rodar([vaga(1, "Analista de Automação RPA")])
        self.assertEqual(r["gravadas"], 1)
        row = self.con.execute("SELECT * FROM vagas").fetchone()
        self.assertEqual(row["id"], "li:1")
        self.assertEqual(row["link"], "https://www.linkedin.com/jobs/view/1/")
        self.assertIn("sem descrição", row["descricao"])

    def test_glassdoor_usa_id_puro_e_link_limpo(self):
        self.rodar([vaga(1010300139153, "Analista de Suporte RPA", fonte="glassdoor")])
        row = self.con.execute("SELECT * FROM vagas").fetchone()
        self.assertEqual(row["id"], "1010300139153")
        self.assertEqual(row["link"], "https://www.glassdoor.com.br/job-listing/j.htm?jl=1010300139153")
        self.assertNotIn("?pos=", row["link"])

    def test_ignora_titulo_sem_sinal_e_titulo_bloqueado(self):
        r = self.rodar([vaga(1, "Desenvolvedor Java Sênior"), vaga(2, "Analista RPA presencial")])
        self.assertEqual(r["gravadas"], 0)
        self.assertEqual(r["irrelevantes"], 2)

    def test_nao_repete_mesma_vaga_nem_mesma_chave_empresa_titulo(self):
        self.rodar([vaga(1, "Analista de Automação RPA")])
        r = self.rodar([vaga(1, "Analista de Automação RPA"), vaga(2, "Analista de Automação RPA")])
        self.assertEqual((r["gravadas"], r["conhecidas"]), (0, 2))

    def test_entrada_invalida_nao_quebra(self):
        r = self.rodar([{"fonte": "x", "id": "1", "titulo": "RPA"}, {"fonte": "linkedin", "id": "abc", "titulo": "RPA"},
                        {"fonte": "linkedin", "id": "3", "titulo": ""}])
        self.assertEqual(r["invalidas"], 3)


if __name__ == "__main__":
    unittest.main()
