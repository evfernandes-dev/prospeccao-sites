import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_site
import csv_formatado
import planilha


class TestSegurancaCSV(unittest.TestCase):
    def test_formulas_sao_protegidas(self):
        self.assertEqual(planilha.proteger_csv("=1+1"), "'=1+1")
        self.assertEqual(planilha.proteger_csv("@cmd"), "'@cmd")
        self.assertEqual(planilha.proteger_csv("+1+1"), "'+1+1")
        self.assertEqual(planilha.proteger_csv("-3"), "'-3")

    def test_telefone_internacional_e_preservado(self):
        self.assertEqual(
            planilha.proteger_csv("+55 71 99999-9999"),
            "+55 71 99999-9999",
        )


class TestLeituraCSV(unittest.TestCase):
    def test_detecta_ponto_e_virgula_com_titulo(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "teste.csv"
            caminho.write_text(
                "Lista de teste\nEmpresa;WhatsApp;Site;Diagnóstico\nA;+55 71 90000-0000;Sem site;Sem site\n",
                encoding="utf-8-sig",
            )
            self.assertEqual(csv_formatado.detectar_delimitador(caminho), ";")

    def test_detecta_virgula(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "teste.csv"
            caminho.write_text(
                "Empresa,WhatsApp,Site,Diagnóstico\nA,+55 71 90000-0000,Sem site,Sem site\n",
                encoding="utf-8-sig",
            )
            self.assertEqual(csv_formatado.detectar_delimitador(caminho), ",")

    def test_cabecalho_depois_de_titulo(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "teste.csv"
            caminho.write_text(
                "Lista de teste\n"
                "Nome;Telefone;Evidência;Localização;Site;Motivo\n"
                "Clínica Teste;+55 71 90000-0000;https://wa.me/5571900000000;Salvador - BA;Sem site;\n",
                encoding="utf-8-sig",
            )
            registros = csv_formatado.ler_csv(caminho)
            self.assertEqual(len(registros), 1)
            self.assertEqual(registros[0]["empresa"], "Clínica Teste")
            self.assertIn("wa.me", registros[0]["whatsapp_evidencia"])

    def test_json_com_whatsapp_evidencia(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "dados.json"
            caminho.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Clínica Teste",
                            "whatsapp": "+55 71 90000-0000",
                            "whatsapp_evidencia": "https://wa.me/5571900000000",
                            "site": "",
                            "diagnostico": "",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            registros = planilha.carregar_registros(caminho)
            self.assertTrue(registros[0]["whatsapp_evidencia"])


class TestXLSX(unittest.TestCase):
    def test_cores_e_resumo(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "teste.xlsx"
            csv_formatado.gerar_xlsx(
                [
                    {
                        "empresa": "Com evidência",
                        "whatsapp": "+55 71 90000-0000",
                        "whatsapp_evidencia": "https://wa.me/5571900000000",
                        "localizacao": "Salvador - BA",
                        "site": "",
                        "diagnostico": "Sem site",
                    },
                    {
                        "empresa": "Sem evidência",
                        "whatsapp": "+55 71 90000-0001",
                        "whatsapp_evidencia": "",
                        "localizacao": "Salvador - BA",
                        "site": "siteforadoar.com.br",
                        "diagnostico": "Site fora do ar",
                    },
                ],
                saida,
            )
            from openpyxl import load_workbook

            wb = load_workbook(saida)
            ws = wb["Leads"]
            self.assertEqual(ws["A1"].value, "Empresa")
            self.assertEqual(ws["A1"].fill.fgColor.rgb, "00000000")
            self.assertEqual(ws["B2"].fill.fgColor.rgb, "0000B050")
            self.assertNotEqual(ws["B3"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(ws["E2"].fill.fgColor.rgb, "00C00000")
            self.assertEqual(ws["F3"].fill.fgColor.rgb, "00C00000")
            self.assertGreaterEqual(ws.row_dimensions[2].height, 24)
            self.assertEqual(wb["Resumo"]["B3"].value, "=COUNTA(Leads!A:A)-1")

    def test_formatar_csv_existente(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "entrada.csv"
            saida = Path(pasta) / "saida.xlsx"
            entrada.write_text(
                "Empresa;WhatsApp;Localização;Evidência;Site;Diagnóstico\n"
                "Clínica Teste;+55 71 90000-0000;Salvador - BA;"
                "https://wa.me/5571900000000;Sem site;Sem site\n",
                encoding="utf-8-sig",
            )
            csv_formatado.formatar_csv(entrada, saida, abrir=False)
            self.assertTrue(saida.is_file())
            from openpyxl import load_workbook

            ws = load_workbook(saida)["Leads"]
            self.assertEqual(ws.max_row, 2)
            self.assertEqual(ws["B2"].fill.fgColor.rgb, "0000B050")


class TestCheckSite(unittest.TestCase):
    def test_viewport(self):
        self.assertTrue(check_site.analisar_html('<meta name="viewport" content="width=device-width">')["viewport"])
        self.assertFalse(check_site.analisar_html("<html><body>sem meta</body></html>")["viewport"])

    def test_diagnostico(self):
        self.assertEqual(
            check_site.diagnosticar(status=503, https=True, viewport=True),
            "Site fora do ar",
        )
        self.assertEqual(
            check_site.diagnosticar(status=200, https=False, viewport=False),
            "Site sem HTTPS; não responsivo",
        )
        self.assertEqual(
            check_site.diagnosticar(status=403, https=True, viewport=None, bloqueado=True),
            "",
        )
        self.assertEqual(
            check_site.diagnosticar(certificado_invalido=True, https=True, viewport=True),
            "Certificado SSL inválido",
        )


if __name__ == "__main__":
    unittest.main()
