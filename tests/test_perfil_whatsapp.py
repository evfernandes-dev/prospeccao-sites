import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_whatsapp
import planilha


NUMERO = "5581999991234"
VARIANTE = "558199991234"


def resposta(numero=NUMERO, **campos):
    dados = dict(status="found", exists=True, number=numero, account=numero,
                 name=" Ana ", nameSource="pushName")
    dados.update(campos)
    return io.BytesIO(json.dumps(dados).encode())


@patch.dict("os.environ", {"WHATSAPP_CHECK_API_URL": "https://teste.invalid",
                           "WHATSAPP_CHECK_API_METHOD": "POST"}, clear=True)
class TestPerfil(unittest.TestCase):
    def test_nome_opcional(self):
        for origem in ("pushName", "verifiedName", "businessName"):
            with patch("urllib.request.urlopen", return_value=resposta(nameSource=origem)):
                dados = check_whatsapp.verificar(NUMERO)
                self.assertEqual(dados["whatsapp_nome"], "Ana")
                self.assertEqual(dados["whatsapp_nome_fonte"], origem)
        for corpo in (resposta(name=None), resposta(nameSource="outra"),
                      resposta(account=VARIANTE), io.BytesIO(b'{"exists":true}')):
            with patch("urllib.request.urlopen", return_value=corpo):
                dados = check_whatsapp.verificar(NUMERO)
                self.assertTrue(dados["whatsapp"])
                self.assertIsNone(dados["whatsapp_nome"])
                self.assertIsNone(dados["whatsapp_nome_fonte"])

    def test_variante_em_lote(self):
        divergencia = resposta(status="account_mismatch", exists=None,
                               matchType="ninth_digit", account=VARIANTE)
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "dados.json"
            saida = Path(pasta) / "validado.json"
            entrada.write_text(json.dumps([{"telefone": NUMERO},
                                           {"whatsapp_nome": "Anterior"}]))
            with patch("urllib.request.urlopen", side_effect=[
                divergencia, resposta(VARIANTE, name="Loja", nameSource="verifiedName")
            ]) as api, patch("sys.stdout", new_callable=io.StringIO):
                planilha.comando_validar_whatsapp(SimpleNamespace(dados=entrada, saida=saida))
            self.assertEqual(api.call_count, 2)
            lead, vazio = json.loads(saida.read_text(encoding="utf-8"))
            self.assertEqual(lead["telefone"], NUMERO)
            self.assertEqual(lead["whatsapp_conta"], VARIANTE)
            self.assertEqual(lead["whatsapp_nome"], "Loja")
            self.assertEqual(lead["whatsapp_nome_fonte"], "verifiedName")
            self.assertIsNone(vazio["whatsapp_nome"])

    def test_exportacao_opcional(self):
        import csv_formatado
        from openpyxl import load_workbook

        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "dados.json"
            csv = entrada.with_suffix(".csv")
            xlsx = entrada.with_suffix(".xlsx")
            lead = {"empresa": "Loja", "whatsapp": NUMERO}
            for nome, colunas in [(None, 6), ("\x01=1+1", 7)]:
                lead.update(whatsapp_nome=nome, whatsapp_conta=VARIANTE)
                entrada.write_text(json.dumps([lead]))
                registros = planilha.carregar_registros(entrada)
                planilha.escrever_csv(registros, csv)
                lidos = csv_formatado.ler_csv(csv)
                csv_formatado.gerar_xlsx(lidos, xlsx)
                wb = load_workbook(xlsx)
                ws = wb["Leads"]
                self.assertEqual(ws.max_column, colunas)
                self.assertEqual(ws["F1"].value, "Oportunidade")
                if nome:
                    self.assertEqual(ws.auto_filter.ref, "A1:G2")
                    self.assertEqual(ws["G1"].value, "Nome WhatsApp")
                    self.assertEqual(ws["G2"].value, f"'=1+1 (+{VARIANTE})")
                    self.assertEqual(ws["G2"].data_type, "s")
                wb.close()
