from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import duckdb

from src.etl import NOME_PACOTE, ler_csv


class ImportacaoTests(unittest.TestCase):
    def test_caminho_e_cabecalho_sao_tratados_como_dados(self):
        with TemporaryDirectory() as pasta, duckdb.connect() as con:
            arquivo = Path(pasta) / "dados d'abril.csv"
            arquivo.write_text('Data Finalização;Local\n29/11/2026;Teste\n', encoding="utf-8")
            con.register("mes_0", ler_csv(con, arquivo))
            self.assertEqual(con.execute("SELECT data_finalizacao, local FROM mes_0").fetchall(),
                             [("29/11/2026", "Teste")])

    def test_nome_de_pacote_nao_aceita_diretorio(self):
        self.assertIsNotNone(NOME_PACOTE.fullmatch("finalizadas_202611.zip"))
        self.assertIsNone(NOME_PACOTE.fullmatch("finalizadas_202611/dados.zip"))
        self.assertIsNone(NOME_PACOTE.fullmatch("finalizadas_202611\\dados.zip"))
