import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_site
import check_whatsapp
import csv_formatado
import planilha
import site_utils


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
    def test_preserva_aspas_acentos_e_delimitador_no_nome(self):
        from openpyxl import load_workbook

        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "entrada.csv"
            saida = Path(pasta) / "saida.xlsx"
            entrada.write_text(
                'Empresa;Localização\n"Café; ""Dois Irmãos""";Recife\n',
                encoding="utf-8-sig",
            )

            csv_formatado.formatar_csv(entrada, saida, abrir=False)

            planilha = load_workbook(saida)["Leads"]
            self.assertEqual(planilha["A2"].value, 'Café; "Dois Irmãos"')
            self.assertEqual(planilha["C2"].value, "Recife")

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
            # Lead 1 não tem site: quente, vermelho.
            self.assertEqual(ws["D2"].value, "Sem site")
            self.assertEqual(ws["D2"].fill.fgColor.rgb, "00C00000")
            self.assertEqual(ws["F2"].value, "Quente")
            # Lead 2 tem site próprio fora do ar: morno, âmbar.
            self.assertEqual(ws["D3"].value, "Site próprio")
            self.assertEqual(ws["E3"].value, "Site fora do ar")
            self.assertEqual(ws["F3"].value, "Morno")
            self.assertEqual(ws["D3"].fill.fgColor.rgb, "00ED7D31")
            self.assertEqual(ws.max_column, 6)
            self.assertNotIn("Evidência", [ws.cell(row=1, column=c).value for c in range(1, 7)])
            self.assertGreaterEqual(ws.row_dimensions[2].height, 24)
            self.assertEqual(wb["Resumo"]["B3"].value, "=COUNTA(Leads!A:A)-1")
            self.assertEqual(wb["Resumo"]["B4"].value, '=COUNTIF(Leads!F:F,"Quente")')

    def test_resumo_conta_whatsapp_com_telefone_e_evidencia(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "teste.xlsx"
            csv_formatado.gerar_xlsx(
                [
                    {
                        "empresa": "Com telefone e evidência",
                        "whatsapp": "+55 71 90000-0000",
                        "whatsapp_evidencia": "https://wa.me/5571900000000",
                        "localizacao": "Salvador - BA",
                        "site": "",
                        "diagnostico": "Sem site",
                    },
                    {
                        "empresa": "Só evidência",
                        "whatsapp": "",
                        "whatsapp_evidencia": "https://wa.me/5571900000001",
                        "localizacao": "Salvador - BA",
                        "site": "",
                        "diagnostico": "Sem site",
                    },
                    {
                        "empresa": "Só telefone",
                        "whatsapp": "+55 71 90000-0002",
                        "whatsapp_evidencia": "",
                        "localizacao": "Salvador - BA",
                        "site": "",
                        "diagnostico": "Sem site",
                    },
                ],
                saida,
            )
            from openpyxl import load_workbook

            wb = load_workbook(saida)
            ws = wb["Leads"]
            self.assertEqual(ws["B2"].fill.fgColor.rgb, "0000B050")
            self.assertNotEqual(ws["B3"].fill.fgColor.rgb, "0000B050")
            self.assertNotEqual(ws["B4"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(wb["Resumo"]["B7"].value, 1)
            self.assertEqual(wb["Resumo"]["B8"].value, "=IF(B3=0,0,B4/B3)")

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
            self.assertEqual(ws.max_column, 6)
            self.assertEqual(ws["B2"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(ws["D2"].value, "A confirmar")
            self.assertEqual(ws["F2"].value, "Frio")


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

    def test_timeout_nao_verificado(self):
        with patch("check_site.socket.getaddrinfo", return_value=IP_PUBLICO), patch(
            "check_site._abrir",
            side_effect=urllib.error.URLError("timed out"),
        ):
            info = check_site.coletar("https://example.com", timeout=1)
        self.assertFalse(info["verificado"])
        self.assertFalse(info["fora_do_ar"])
        self.assertEqual(info["diagnostico"], "")

    def test_http_500_fora_do_ar(self):
        erro = urllib.error.HTTPError("https://example.com", 500, "erro", {}, None)
        with patch("check_site.socket.getaddrinfo", return_value=IP_PUBLICO), patch(
            "check_site._abrir", side_effect=erro
        ):
            info = check_site.coletar("https://example.com", timeout=1)
        self.assertTrue(info["verificado"])
        self.assertTrue(info["fora_do_ar"])
        self.assertEqual(info["diagnostico"], "Site fora do ar")


class TestDedupe(unittest.TestCase):
    def test_lead_sem_telefone_e_site_nao_e_descartado(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "existente.csv"
            dados = Path(pasta) / "novos.json"
            saida = Path(pasta) / "atualizada.csv"
            xlsx = Path(pasta) / "atualizada.xlsx"
            entrada.write_text(
                "Empresa;WhatsApp;Localização;Evidência;Site;Diagnóstico\n"
                "Clínica Vida;;Pina;;;Sem site\n"
                "Clínica Outra;+55 31 90000-0000;Boa Viagem;"
                "https://wa.me/5531900000000;Sem site;Sem site\n",
                encoding="utf-8-sig",
            )
            dados.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Clínica Vida",
                            "whatsapp": "",
                            "whatsapp_evidencia": "",
                            "localizacao": "Savassi",
                            "site": "",
                            "diagnostico": "",
                        },
                        {
                            "empresa": "Clínica Outra",
                            "whatsapp": "+55 31 90000-0000",
                            "whatsapp_evidencia": "https://wa.me/5531900000000",
                            "localizacao": "Boa Viagem",
                            "site": "",
                            "diagnostico": "",
                        },
                    ]
                ),
                encoding="utf-8",
            )
            resultado = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "planilha.py"),
                    "csv-adicionar",
                    str(entrada),
                    str(dados),
                    "--saida",
                    str(saida),
                    "--xlsx",
                    str(xlsx),
                    "--nao-abrir",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            info = json.loads(resultado.stdout)
            self.assertEqual(info["adicionadas"], 1)
            self.assertEqual(info["ignoradas_duplicadas"], 1)
            self.assertEqual(info["total_no_csv"], 3)
            linhas = saida.read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(len(linhas), 4)
            self.assertIn("Savassi", saida.read_text(encoding="utf-8-sig"))


class TestCLI(unittest.TestCase):
    def test_csv_com_quatro_leads(self):
        with tempfile.TemporaryDirectory() as pasta:
            dados = Path(pasta) / "dados.json"
            saida = Path(pasta) / "leads.csv"
            xlsx = Path(pasta) / "leads.xlsx"
            registros = []
            for indice in range(4):
                registros.append(
                    {
                        "empresa": "Clínica %d" % (indice + 1),
                        "whatsapp": "+55 31 90000-%04d" % indice,
                        "whatsapp_evidencia": "https://wa.me/553190000000%d" % indice,
                        "localizacao": "Belo Horizonte - MG",
                        "site": "",
                        "confirmacao": "Maps 12/12/2026: ficha sem campo Site; busca web 12/12/2026: sem domínio",
                        "diagnostico": "",
                    }
                )
            dados.write_text(json.dumps(registros), encoding="utf-8")
            resultado = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "planilha.py"),
                    "csv",
                    str(saida),
                    str(dados),
                    "--xlsx",
                    str(xlsx),
                    "--nao-abrir",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            info = json.loads(resultado.stdout)
            self.assertEqual(info["leads"], 4)
            from openpyxl import load_workbook

            ws = load_workbook(xlsx)["Leads"]
            self.assertEqual(ws.max_row, 5)
            self.assertEqual(
                sum(
                    1
                    for linha in range(2, 6)
                    if ws.cell(row=linha, column=2).fill.fgColor.rgb == "0000B050"
                ),
                4,
            )
            self.assertEqual(
                sum(
                    1
                    for linha in range(2, 6)
                    if ws.cell(row=linha, column=4).fill.fgColor.rgb == "00C00000"
                ),
                4,
            )


class TestAbertura(unittest.TestCase):
    def test_abrir_arquivo_windows(self):
        with patch("csv_formatado.os.name", "nt"), patch(
            "csv_formatado.os.startfile", create=True
        ) as startfile:
            self.assertTrue(csv_formatado.abrir_arquivo("teste.xlsx"))
            startfile.assert_called_once_with("teste.xlsx")


class TestSitesNaoProprios(unittest.TestCase):
    DOMINIOS = [
        "instagram.com",
        "linktr.ee",
        "wa.me",
        "ifood.com.br",
        "doctoralia.com.br",
        "fb.me",
        "t.me",
        "x.com",
    ]

    def test_redes_e_links_nao_sao_site_proprio(self):
        for dominio in self.DOMINIOS:
            with self.subTest(dominio=dominio):
                self.assertEqual(site_utils.extrair_dominio("https://" + dominio + "/perfil"), "")
                self.assertEqual(site_utils.extrair_dominio("www." + dominio), "")

    def test_site_proprio_continua_sendo_extraido(self):
        self.assertEqual(
            site_utils.extrair_dominio("https://www.clinicaexemplo.com.br/agendar"),
            "clinicaexemplo.com.br",
        )

    def test_csv_e_xlsx_classificam_rede_social(self):
        with tempfile.TemporaryDirectory() as pasta:
            dados = Path(pasta) / "dados.json"
            dados.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Clínica Teste",
                            "whatsapp": "+55 71 90000-0000",
                            "localizacao": "Salvador - BA",
                            "site": "https://instagram.com/clinicateste",
                            "diagnostico": "",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            registros = planilha.carregar_registros(dados)
            csv_saida = Path(pasta) / "saida.csv"
            planilha.escrever_csv(registros, csv_saida)
            xlsx_saida = Path(pasta) / "saida.xlsx"
            csv_formatado.gerar_xlsx(registros, xlsx_saida)

            texto_csv = csv_saida.read_text(encoding="utf-8-sig")
            linhas = list(csv.reader(io.StringIO(texto_csv), delimiter=";"))
            self.assertEqual(linhas[1][3], "Só rede social")
            self.assertEqual(linhas[1][4], "instagram.com")
            self.assertEqual(linhas[1][5], "Quente")

            from openpyxl import load_workbook

            ws = load_workbook(xlsx_saida)["Leads"]
            self.assertEqual(ws["D2"].value, "Só rede social")
            self.assertEqual(ws["E2"].value, "instagram.com")
            self.assertEqual(ws["F2"].value, "Quente")


class TestRegraSomenteSemSite(unittest.TestCase):
    """O filtro antigo continua disponível em `--somente-sem-site`."""

    def test_json_com_site_proprio_e_descartado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "dados.json"
            caminho.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Com Site",
                            "whatsapp": "+55 81 90000-0000",
                            "site": "https://clinicaexemplo.com.br",
                        },
                        {
                            "empresa": "Sem Site",
                            "whatsapp": "+55 81 90000-0001",
                            "site": "https://instagram.com/perfil",
                        },
                    ]
                ),
                encoding="utf-8",
            )
            registros = planilha.carregar_registros(caminho, somente_sem_site=True)
            self.assertEqual(len(registros), 1)
            self.assertEqual(registros[0]["empresa"], "Sem Site")
            self.assertEqual(registros[0]["presenca"], "rede_social")
            self.assertEqual(registros[0]["oportunidade"], "quente")

    def test_sem_filtro_o_site_proprio_entra_classificado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "dados.json"
            caminho.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Com Site",
                            "whatsapp": "+55 81 90000-0000",
                            "site": "https://clinicaexemplo.com.br",
                        },
                        {
                            "empresa": "Sem Site",
                            "whatsapp": "+55 81 90000-0001",
                            "site": "https://instagram.com/perfil",
                        },
                    ]
                ),
                encoding="utf-8",
            )
            registros = planilha.carregar_registros(caminho)
            self.assertEqual(len(registros), 2)
            categorias = {r["empresa"]: r["presenca"] for r in registros}
            self.assertEqual(categorias["Com Site"], "site_proprio")
            self.assertEqual(categorias["Sem Site"], "rede_social")
            niveis = {r["empresa"]: r["oportunidade"] for r in registros}
            self.assertEqual(niveis["Com Site"], "frio")
            self.assertEqual(niveis["Sem Site"], "quente")

    def test_csv_com_site_proprio_e_descartado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada.csv"
            caminho.write_text(
                "Empresa;WhatsApp;Localização;Presença;Detalhe;Oportunidade\n"
                "Com Site;+55 81 90000-0000;Recife;Site próprio;clinicaexemplo.com.br;Frio\n"
                "Sem Site;+55 81 90000-0001;Recife;Sem site;"
                "Maps 12/12/2026: ficha sem campo Site, busca web 12/12/2026: sem domínio;Quente\n",
                encoding="utf-8-sig",
            )
            registros = csv_formatado.ler_csv(caminho, somente_sem_site=True)
            self.assertEqual(len(registros), 1)
            self.assertEqual(registros[0]["empresa"], "Sem Site")
            self.assertEqual(registros[0]["site"], "")
            self.assertEqual(
                len(csv_formatado.ler_csv(caminho)), 2, "sem filtro, os dois entram"
            )

    def test_csv_nao_vaza_evidencia_de_whatsapp(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "saida.csv"
            planilha.escrever_csv(
                [
                    {
                        "empresa": "Teste",
                        "whatsapp": "+55 81 90000-0000",
                        "whatsapp_evidencia": "https://wa.me/5581900000000",
                        "localizacao": "Recife",
                        "site": "clinicaexemplo.com.br",
                        "presenca": "site_proprio",
                        "detalhe": "Site sem HTTPS",
                        "oportunidade": "morno",
                        "diagnostico": "Site sem HTTPS",
                    }
                ],
                saida,
            )
            linhas = list(
                csv.reader(io.StringIO(saida.read_text(encoding="utf-8-sig")), delimiter=";")
            )
            self.assertEqual(
                linhas[0],
                [
                    "Empresa",
                    "WhatsApp",
                    "Localização",
                    "Presença",
                    "Detalhe",
                    "Oportunidade",
                ],
            )
            self.assertEqual(linhas[1][3], "Site próprio")
            self.assertEqual(linhas[1][5], "Morno")
            self.assertNotIn("wa.me", saida.read_text(encoding="utf-8-sig"))


class TestWhatsAppStatus(unittest.TestCase):
    def test_status_whatsapp_fica_verde_sem_evidencia(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "teste.xlsx"
            csv_formatado.gerar_xlsx(
                [
                    {
                        "empresa": "Confirmado",
                        "whatsapp": "+55 81 90000-0000",
                        "whatsapp_status": "whatsapp",
                        "whatsapp_evidencia": "",
                        "localizacao": "Recife",
                        "site": "",
                        "diagnostico": "",
                    }
                ],
                saida,
            )
            from openpyxl import load_workbook

            wb = load_workbook(saida)
            self.assertEqual(wb["Leads"]["B2"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(wb["Resumo"]["B7"].value, 1)

    def test_status_nao_whatsapp_nao_fica_verde_mesmo_com_evidencia(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "teste.xlsx"
            csv_formatado.gerar_xlsx(
                [
                    {
                        "empresa": "Nao WhatsApp",
                        "whatsapp": "+55 81 90000-0000",
                        "whatsapp_status": "nao_whatsapp",
                        "whatsapp_evidencia": "https://wa.me/5581900000000",
                        "localizacao": "Recife",
                        "site": "",
                        "diagnostico": "",
                    }
                ],
                saida,
            )
            from openpyxl import load_workbook

            wb = load_workbook(saida)
            self.assertNotEqual(wb["Leads"]["B2"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(wb["Resumo"]["B7"].value, 0)

    def test_status_nao_verificado_usa_evidencia_publica(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "teste.xlsx"
            csv_formatado.gerar_xlsx(
                [
                    {
                        "empresa": "Evidencia",
                        "whatsapp": "+55 81 90000-0000",
                        "whatsapp_status": "nao_verificado",
                        "whatsapp_evidencia": "https://wa.me/5581900000000",
                        "localizacao": "Recife",
                        "site": "",
                        "diagnostico": "",
                    }
                ],
                saida,
            )
            from openpyxl import load_workbook

            wb = load_workbook(saida)
            self.assertEqual(wb["Leads"]["B2"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(wb["Resumo"]["B7"].value, 1)

    def test_csv_com_coluna_status_whatsapp(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada.csv"
            caminho.write_text(
                "Empresa;WhatsApp;Localização;Site;Diagnóstico;Status WhatsApp\n"
                "Confirmado;+55 81 90000-0000;Recife;SEM SITE;Sem site;whatsapp\n",
                encoding="utf-8-sig",
            )
            registros = csv_formatado.ler_csv(caminho)
            self.assertEqual(registros[0]["whatsapp_status"], "whatsapp")


class TestCheckWhatsApp(unittest.TestCase):
    def test_interpreta_campos_comuns(self):
        self.assertTrue(check_whatsapp.interpretar_resposta({"exists": True}))
        self.assertFalse(check_whatsapp.interpretar_resposta({"numberExists": False}))
        self.assertTrue(
            check_whatsapp.interpretar_resposta({"data": {"is_valid": True}})
        )
        self.assertIsNone(check_whatsapp.interpretar_resposta({"foo": "bar"}))

    def test_campo_especifico_da_api(self):
        self.assertFalse(
            check_whatsapp.interpretar_resposta({"status": "invalid"}, campo="status")
        )
        self.assertTrue(
            check_whatsapp.interpretar_resposta({"status": "valid"}, campo="status")
        )

    def test_sem_api_fica_nao_verificado(self):
        resultado = check_whatsapp.verificar("+55 81 90000-0000", url="")
        self.assertFalse(resultado["verificado"])
        self.assertIsNone(resultado["whatsapp"])
        self.assertEqual(resultado["status"], "nao_verificado")
        self.assertEqual(resultado["fonte"], "nao_configurado")

    def test_montar_url(self):
        self.assertEqual(
            check_whatsapp.montar_url(
                "https://api.teste/check?phone={phone}", "5581900000000"
            ),
            "https://api.teste/check?phone=5581900000000",
        )
        self.assertEqual(
            check_whatsapp.montar_url("https://api.teste/check", "5581900000000"),
            "https://api.teste/check?phone=5581900000000",
        )


IP_PUBLICO = [(2, 1, 6, "", ("93.184.216.34", 0))]


class _CabecalhosFalsos:
    def get_content_charset(self):
        return "utf-8"


class _RespostaFalsa:
    status = 200
    headers = _CabecalhosFalsos()

    def __init__(self, html=b'<meta name="viewport" content="width=device-width">'):
        self._html = html

    def geturl(self):
        return "https://exemplo.com.br/"

    def read(self, _limite=-1):
        return self._html

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class TestSSRFCheckSite(unittest.TestCase):
    def test_bloqueia_enderecos_internos(self):
        urls = [
            "http://127.0.0.1/",
            "http://localhost/",
            "http://10.0.0.1/",
            "http://100.64.0.1/",
            "http://198.18.0.1/",
            "http://169.254.169.254/latest/meta-data/",
            "http://192.168.0.10/",
            "http://[::1]/",
            "http://intranet/",
            "file:///etc/passwd",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(check_site.motivo_bloqueio(url))

    def test_coletar_nao_abre_conexao_para_ip_interno(self):
        with patch("check_site._abrir") as abrir:
            info = check_site.coletar("http://127.0.0.1:8080/", timeout=1)
        abrir.assert_not_called()
        self.assertTrue(info["bloqueado"])
        self.assertFalse(info["verificado"])
        self.assertFalse(info["fora_do_ar"])
        self.assertEqual(info["diagnostico"], "")

    def test_redirect_para_ip_privado_e_bloqueado(self):
        handler = check_site._RedirectSeguro()
        requisicao = urllib.request.Request("https://exemplo.com.br/")
        with self.assertRaises(check_site.BloqueioURL):
            handler.redirect_request(requisicao, None, 302, "Found", {}, "http://10.0.0.1/admin")

    def test_redirect_para_site_publico_continua(self):
        handler = check_site._RedirectSeguro()
        requisicao = urllib.request.Request("https://exemplo.com.br/")
        with patch("check_site.socket.getaddrinfo", return_value=IP_PUBLICO):
            nova = handler.redirect_request(
                requisicao, None, 302, "Found", {}, "https://outro-site.com.br/"
            )
        self.assertEqual(nova.full_url, "https://outro-site.com.br/")

    def test_coletar_site_publico_continua_funcionando(self):
        with patch("check_site.socket.getaddrinfo", return_value=IP_PUBLICO), patch(
            "check_site._abrir", return_value=_RespostaFalsa()
        ):
            info = check_site.coletar("https://exemplo.com.br/", timeout=1)
        self.assertTrue(info["verificado"])
        self.assertFalse(info["bloqueado"])
        self.assertEqual(info["status"], 200)
        self.assertTrue(info["https"])

    def test_redirect_bloqueado_vira_nao_verificado_e_nao_fora_do_ar(self):
        bloqueio = check_site.BloqueioURL("http://10.0.0.1/", "endereço privado")
        with patch("check_site.socket.getaddrinfo", return_value=IP_PUBLICO), patch(
            "check_site._abrir", side_effect=bloqueio
        ):
            info = check_site.coletar("https://exemplo.com.br/", timeout=1)
        self.assertTrue(info["bloqueado"])
        self.assertFalse(info["verificado"])
        self.assertFalse(info["fora_do_ar"])
        self.assertEqual(info["diagnostico"], "")


class TestDominioComTextoEmVolta(unittest.TestCase):
    """N1: site cercado de texto precisa descartar o lead."""

    def test_site_com_observacao_ao_lado_e_detectado(self):
        casos = [
            "www.temsite.com.br (fora do ar)",
            "temsite.com.br - desatualizado",
            "Site: https://temsite.com.br/sobre",
            "tem site, temsite.com.br, antigo",
        ]
        for valor in casos:
            with self.subTest(valor=valor):
                self.assertEqual(site_utils.extrair_dominio(valor), "temsite.com.br")
                self.assertTrue(site_utils.tem_site_proprio(valor))

    def test_rede_social_com_texto_ao_lado_continua_sem_site(self):
        casos = [
            "só instagram.com/padaria",
            "https://www.instagram.com/padaria (bio)",
            "linktr.ee/padaria e wa.me/5581900000000",
        ]
        for valor in casos:
            with self.subTest(valor=valor):
                self.assertEqual(site_utils.extrair_dominio(valor), "")

    def test_email_nao_conta_como_site(self):
        self.assertEqual(site_utils.extrair_dominio("contato@exemplo.com.br"), "")

    def test_perfil_com_arroba_e_frase_nao_viram_dominio(self):
        self.assertEqual(site_utils.extrair_dominio("Instagram @padaria.oficial"), "")
        self.assertEqual(site_utils.extrair_dominio("SEM SITE"), "")
        self.assertEqual(site_utils.extrair_dominio("EXEMPLO .COM"), "")

    def test_json_com_site_cercado_de_texto_e_descartado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "dados.json"
            caminho.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Com Site",
                            "whatsapp": "+55 81 90000-0000",
                            "site": "www.temsite.com.br (fora do ar)",
                        },
                        {
                            "empresa": "Sem Site",
                            "whatsapp": "+55 81 90000-0001",
                            "site": "instagram.com/perfil",
                        },
                    ]
                ),
                encoding="utf-8",
            )
            registros = planilha.carregar_registros(caminho, somente_sem_site=True)
            self.assertEqual([r["empresa"] for r in registros], ["Sem Site"])
            todos = planilha.carregar_registros(caminho)
            self.assertEqual(
                {r["empresa"]: r["presenca"] for r in todos},
                {"Com Site": "site_proprio", "Sem Site": "rede_social"},
            )


class TestAgregadoresNaoSaoSite(unittest.TestCase):
    """N5: cardápio e agenda em agregador não é site próprio."""

    DOMINIOS = [
        "goomer.app",
        "anota.ai",
        "aiqfome.com",
        "bio.link",
        "beacons.ai",
        "g.page",
        "cardapioweb.com",
        "booksy.com",
    ]

    def test_agregadores_nao_descartam_o_lead(self):
        for dominio in self.DOMINIOS:
            with self.subTest(dominio=dominio):
                self.assertEqual(site_utils.extrair_dominio("https://" + dominio + "/x"), "")

    def test_subdominio_de_agregador_tambem_nao_e_site(self):
        self.assertEqual(site_utils.extrair_dominio("https://pedido.aiqfome.com/x"), "")
        self.assertEqual(site_utils.extrair_dominio("https://delivery.anota.ai/x"), "")


class TestEvidenciaWhatsApp(unittest.TestCase):
    """N4: verde só com link de WhatsApp ou texto que cite WhatsApp."""

    def test_texto_livre_nao_e_evidencia(self):
        for valor in ["achei no insta", "telefone da fachada", "site", "x"]:
            with self.subTest(valor=valor):
                self.assertFalse(site_utils.evidencia_whatsapp_valida(valor))
                self.assertFalse(
                    site_utils.whatsapp_confirmado("81999999999", "nao_verificado", valor)
                )

    def test_link_e_texto_explicito_sao_evidencia(self):
        validos = [
            "https://wa.me/5581900000000",
            "https://api.whatsapp.com/send?phone=5581900000000",
            "wa.link/abc123",
            "botão WhatsApp na bio do Instagram",
            "o perfil diz Whats App para pedidos",
        ]
        for valor in validos:
            with self.subTest(valor=valor):
                self.assertTrue(site_utils.evidencia_whatsapp_valida(valor))
                self.assertTrue(
                    site_utils.whatsapp_confirmado("81999999999", "nao_verificado", valor)
                )

    def test_negacao_nao_e_evidencia(self):
        for valor in ["não tem whatsapp", "nao possui whatsapp", "não atende por whatsapp"]:
            with self.subTest(valor=valor):
                self.assertFalse(site_utils.evidencia_whatsapp_valida(valor))

    def test_xlsx_nao_fica_verde_com_evidencia_invalida(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "teste.xlsx"
            csv_formatado.gerar_xlsx(
                [
                    {
                        "empresa": "Sem prova",
                        "whatsapp": "+55 81 90000-0000",
                        "whatsapp_status": "nao_verificado",
                        "whatsapp_evidencia": "achei no insta",
                        "localizacao": "Recife",
                        "site": "",
                        "diagnostico": "",
                    }
                ],
                saida,
            )
            from openpyxl import load_workbook

            wb = load_workbook(saida)
            self.assertNotEqual(wb["Leads"]["B2"].fill.fgColor.rgb, "0000B050")
            self.assertEqual(wb["Resumo"]["B7"].value, 0)


class TestProtecaoIgualNosDoisArquivos(unittest.TestCase):
    """N3: CSV e XLSX precisam mostrar o mesmo texto."""

    REGISTROS = [
        {
            "empresa": "@SUM(1+1)",
            "whatsapp": "-1",
            "whatsapp_status": "nao_verificado",
            "whatsapp_evidencia": "",
            "localizacao": "=cmd|'/c calc'!A1",
            "site": "",
            "diagnostico": "",
        }
    ]

    def test_csv_e_xlsx_tem_o_mesmo_texto(self):
        with tempfile.TemporaryDirectory() as pasta:
            csv_saida = Path(pasta) / "saida.csv"
            xlsx_saida = Path(pasta) / "saida.xlsx"
            registros = [
                {
                    chave: planilha.texto_seguro(valor) if chave != "diagnostico" else valor
                    for chave, valor in self.REGISTROS[0].items()
                }
            ]
            planilha.escrever_csv(registros, csv_saida)
            csv_formatado.gerar_xlsx(registros, xlsx_saida)

            linhas = list(
                csv.reader(
                    io.StringIO(csv_saida.read_text(encoding="utf-8-sig")), delimiter=";"
                )
            )
            from openpyxl import load_workbook

            ws = load_workbook(xlsx_saida)["Leads"]
            for coluna in range(1, 7):
                with self.subTest(coluna=coluna):
                    # openpyxl guarda célula vazia como None; no CSV ela é "".
                    self.assertEqual(
                        linhas[1][coluna - 1],
                        ws.cell(row=2, column=coluna).value or "",
                    )

    def test_xlsx_neutraliza_arroba_e_menos(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "saida.xlsx"
            csv_formatado.gerar_xlsx(self.REGISTROS, saida)
            from openpyxl import load_workbook

            ws = load_workbook(saida)["Leads"]
            self.assertEqual(ws["A2"].value, "'@SUM(1+1)")
            self.assertEqual(ws["B2"].value, "'-1")
            self.assertEqual(ws["C2"].value, "'=cmd|'/c calc'!A1")

    def test_protecao_e_idempotente(self):
        self.assertEqual(site_utils.proteger_csv(site_utils.proteger_csv("@cmd")), "'@cmd")
        self.assertEqual(
            site_utils.proteger_csv(site_utils.proteger_csv("+55 71 99999-9999")),
            "+55 71 99999-9999",
        )


class TestDedupeNoComandoCsv(unittest.TestCase):
    """F2: o comando csv novo também precisa deduplicar."""

    def _rodar(self, registros, pasta):
        dados = Path(pasta) / "dados.json"
        saida = Path(pasta) / "leads.csv"
        xlsx = Path(pasta) / "leads.xlsx"
        dados.write_text(json.dumps(registros), encoding="utf-8")
        resultado = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "planilha.py"),
                "csv",
                str(saida),
                str(dados),
                "--xlsx",
                str(xlsx),
                "--nao-abrir",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(resultado.stdout)

    def test_lead_repetido_entra_uma_vez(self):
        lead = {
            "empresa": "Padaria X",
            "whatsapp": "+55 81 91234-5678",
            "localizacao": "Pina",
            "site": "",
            "diagnostico": "",
        }
        with tempfile.TemporaryDirectory() as pasta:
            info = self._rodar([lead, dict(lead)], pasta)
        self.assertEqual(info["leads"], 1)
        self.assertEqual(info["ignoradas_duplicadas"], 1)

    def test_sem_telefone_deduplica_por_local(self):
        base = {"whatsapp": "", "site": "", "diagnostico": ""}
        iguais = [
            dict(base, empresa="Clínica Vida", localizacao="Pina"),
            dict(base, empresa="Clínica Vida", localizacao="Pina"),
        ]
        with tempfile.TemporaryDirectory() as pasta:
            info = self._rodar(iguais, pasta)
        self.assertEqual(info["leads"], 1)
        self.assertEqual(info["ignoradas_duplicadas"], 1)

    def test_mesmo_nome_em_praca_diferente_continua(self):
        base = {"whatsapp": "", "site": "", "diagnostico": ""}
        distintos = [
            dict(base, empresa="Clínica Vida", localizacao="Pina"),
            dict(base, empresa="Clínica Vida", localizacao="Savassi"),
        ]
        with tempfile.TemporaryDirectory() as pasta:
            info = self._rodar(distintos, pasta)
        self.assertEqual(info["leads"], 2)
        self.assertEqual(info["ignoradas_duplicadas"], 0)

    def test_deduplicar_e_funcao_pura(self):
        existentes = [{"empresa": "A", "whatsapp": "8199990000", "localizacao": "Pina"}]
        novos = [
            {"empresa": "A", "whatsapp": "+55 81 9999-0000", "localizacao": "Outro"},
            {"empresa": "B", "whatsapp": "8188880000", "localizacao": "Pina"},
        ]
        lista, adicionadas, ignoradas = planilha.deduplicar(novos, existentes)
        self.assertEqual(len(lista), 2)
        self.assertEqual(adicionadas, 1)
        self.assertEqual(ignoradas, 1)
        self.assertEqual(len(existentes), 1)

    def test_ddi_nao_cria_duplicata(self):
        self.assertEqual(
            planilha.chave_telefone("+55 81 99999-0000"),
            planilha.chave_telefone("81 99999-0000"),
        )
        self.assertEqual(
            planilha.chave_telefone("+55 81 3232-1010"),
            planilha.chave_telefone("(81) 3232-1010"),
        )

    def test_ddd_55_local_nao_perde_digito(self):
        self.assertEqual(planilha.chave_telefone("(55) 3333-4444"), "5533334444")
        self.assertEqual(planilha.chave_telefone("+55 55 99988-7766"), "55999887766")


class TestTaxonomiaDePresenca(unittest.TestCase):
    """Cada categoria sai do domínio, sem julgamento do agente."""

    CASOS = [
        ("", "sem_presenca", "quente"),
        ("SEM SITE", "sem_presenca", "quente"),
        ("https://instagram.com/padaria", "rede_social", "quente"),
        ("m.facebook.com/padaria", "rede_social", "quente"),
        ("https://ifood.com.br/delivery/x", "agregador", "quente"),
        ("goomer.app/lanchonete", "agregador", "quente"),
        ("https://doctoralia.com.br/clinica", "agregador", "quente"),
        ("linktr.ee/clinica", "link_na_bio", "quente"),
        ("bio.link/padaria", "link_na_bio", "quente"),
        ("bit.ly/padaria", "link_na_bio", "quente"),
        ("wa.me/5581900000000", "contato_whatsapp", "quente"),
        ("https://api.whatsapp.com/send?phone=55", "contato_whatsapp", "quente"),
        ("g.page/clinica", "perfil_google", "quente"),
        ("pizzaria.negocio.site", "perfil_google", "quente"),
        ("loja.wixsite.com/loja", "construtor_gratis", "morno"),
        ("padaria.blogspot.com", "construtor_gratis", "morno"),
        ("https://advocaciaboa.com.br", "site_proprio", "frio"),
        ("www.temsite.com.br (fora do ar)", "site_proprio", "frio"),
    ]

    def test_categoria_e_oportunidade(self):
        for valor, categoria, nivel in self.CASOS:
            with self.subTest(valor=valor):
                presenca = site_utils.classificar_presenca(valor)
                self.assertEqual(presenca.categoria, categoria)
                self.assertEqual(presenca.oportunidade, nivel)
                self.assertEqual(presenca.rotulo, site_utils.ROTULOS[categoria])

    def test_dominio_proprio_ganha_de_rede_social_no_mesmo_texto(self):
        presenca = site_utils.classificar_presenca(
            "instagram.com/padaria e tambem www.padaria.com.br"
        )
        self.assertEqual(presenca.categoria, "site_proprio")
        self.assertEqual(presenca.dominio, "padaria.com.br")

    def test_toda_categoria_tem_rotulo_e_oportunidade(self):
        for categoria in site_utils.ROTULOS:
            with self.subTest(categoria=categoria):
                self.assertIn(categoria, site_utils.OPORTUNIDADES)
                self.assertIn(
                    site_utils.OPORTUNIDADES[categoria], site_utils.ROTULO_OPORTUNIDADE
                )

    def test_categorias_sem_site_sao_as_quentes(self):
        self.assertEqual(
            site_utils.CATEGORIAS_SEM_SITE,
            frozenset(
                {
                    "sem_presenca",
                    "rede_social",
                    "agregador",
                    "link_na_bio",
                    "contato_whatsapp",
                    "perfil_google",
                }
            ),
        )

    def test_site_proprio_com_defeito_vira_morno(self):
        presenca = site_utils.classificar_presenca("https://padaria.com.br")
        self.assertEqual(site_utils.oportunidade_do_lead(presenca, ""), "frio")
        self.assertEqual(
            site_utils.oportunidade_do_lead(presenca, "Site fora do ar"), "morno"
        )
        self.assertEqual(
            site_utils.detalhe_do_lead(presenca, "Site fora do ar"), "Site fora do ar"
        )

    def test_diagnostico_nao_esquenta_quem_nao_tem_site(self):
        presenca = site_utils.classificar_presenca("instagram.com/padaria")
        self.assertEqual(
            site_utils.oportunidade_do_lead(presenca, "Site fora do ar"), "quente"
        )

    def test_construtor_gratis_conta_como_dominio(self):
        self.assertEqual(
            site_utils.extrair_dominio("loja.wixsite.com"), "loja.wixsite.com"
        )
        self.assertTrue(site_utils.tem_site_proprio("loja.wixsite.com"))

    def test_perfil_google_nao_conta_como_dominio(self):
        self.assertEqual(site_utils.extrair_dominio("pizzaria.negocio.site"), "")
        self.assertFalse(site_utils.tem_site_proprio("g.page/clinica"))


class TestSaidaClassificada(unittest.TestCase):
    LEADS = [
        {
            "empresa": "Sem nada",
            "whatsapp": "+55 81 90000-0001",
            "site": "",
            "confirmacao": "Maps 12/12/2026: ficha sem campo Site; busca web 12/12/2026: sem domínio",
            "localizacao": "Pina",
        },
        {
            "empresa": "Insta",
            "whatsapp": "+55 81 90000-0002",
            "site": "instagram.com/insta",
            "localizacao": "Recife",
        },
        {
            "empresa": "Wix",
            "whatsapp": "+55 81 90000-0003",
            "site": "loja.wixsite.com/loja",
            "localizacao": "Recife",
        },
        {
            "empresa": "Própria",
            "whatsapp": "+55 81 90000-0004",
            "site": "https://propria.com.br",
            "localizacao": "Recife",
        },
    ]

    def _rodar(self, pasta, extra=()):
        dados = Path(pasta) / "dados.json"
        saida = Path(pasta) / "leads.csv"
        xlsx = Path(pasta) / "leads.xlsx"
        dados.write_text(json.dumps(self.LEADS), encoding="utf-8")
        resultado = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "planilha.py"),
                "csv",
                str(saida),
                str(dados),
                "--xlsx",
                str(xlsx),
                "--nao-abrir",
                *extra,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(resultado.stdout), saida, xlsx

    def test_resumo_nao_e_tautologico(self):
        with tempfile.TemporaryDirectory() as pasta:
            info, _, xlsx = self._rodar(pasta)
            self.assertEqual(info["leads"], 4)
            self.assertEqual(info["quentes"], 2)
            self.assertEqual(info["mornos"], 1)
            self.assertEqual(info["frios"], 1)
            self.assertEqual(
                info["presencas"],
                {
                    "sem_presenca": 1,
                    "rede_social": 1,
                    "construtor_gratis": 1,
                    "site_proprio": 1,
                },
            )
            from openpyxl import load_workbook

            resumo = load_workbook(xlsx)["Resumo"]
            self.assertEqual(resumo["B4"].value, '=COUNTIF(Leads!F:F,"Quente")')
            self.assertEqual(resumo["B5"].value, '=COUNTIF(Leads!F:F,"Morno")')
            self.assertEqual(resumo["B6"].value, '=COUNTIF(Leads!F:F,"Frio")')

    def test_nenhuma_coluna_e_constante(self):
        with tempfile.TemporaryDirectory() as pasta:
            _, saida, _ = self._rodar(pasta)
            linhas = list(
                csv.reader(
                    io.StringIO(saida.read_text(encoding="utf-8-sig")), delimiter=";"
                )
            )
            for coluna in range(len(linhas[0])):
                valores = {linha[coluna] for linha in linhas[1:]}
                with self.subTest(coluna=linhas[0][coluna]):
                    self.assertGreater(len(valores), 1)

    def test_cores_por_oportunidade(self):
        with tempfile.TemporaryDirectory() as pasta:
            _, _, xlsx = self._rodar(pasta)
            from openpyxl import load_workbook

            ws = load_workbook(xlsx)["Leads"]
            esperado = {2: "00C00000", 3: "00C00000", 4: "00ED7D31", 5: "00A6A6A6"}
            for linha, cor in esperado.items():
                with self.subTest(linha=linha):
                    self.assertEqual(ws.cell(row=linha, column=4).fill.fgColor.rgb, cor)
                    self.assertEqual(ws.cell(row=linha, column=6).fill.fgColor.rgb, cor)

    def test_filtro_somente_sem_site(self):
        with tempfile.TemporaryDirectory() as pasta:
            info, saida, _ = self._rodar(pasta, extra=["--somente-sem-site"])
            self.assertEqual(info["leads"], 2)
            self.assertEqual(info["descartados_pelo_filtro"], 2)
            self.assertEqual(info["frios"], 0)
            self.assertEqual(info["mornos"], 0)
            texto = saida.read_text(encoding="utf-8-sig")
            self.assertNotIn("propria.com.br", texto)
            self.assertNotIn("wixsite.com", texto)

    def test_roundtrip_do_csv_novo(self):
        with tempfile.TemporaryDirectory() as pasta:
            _, saida, _ = self._rodar(pasta)
            registros = csv_formatado.ler_csv(saida)
            categorias = {r["empresa"]: r["presenca"] for r in registros}
            self.assertEqual(
                categorias,
                {
                    "Sem nada": "sem_presenca",
                    "Insta": "rede_social",
                    "Wix": "construtor_gratis",
                    "Própria": "site_proprio",
                },
            )

    def test_csv_antigo_com_coluna_site_continua_lendo(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "antigo.csv"
            caminho.write_text(
                "Empresa;WhatsApp;Localização;Site;Diagnóstico\n"
                "Antigo Sem Site;+55 81 90000-0000;Recife;SEM SITE;Sem site\n"
                "Antigo Insta;+55 81 90000-0001;Recife;instagram.com/x;Sem site\n"
                "Antigo Com Site;+55 81 90000-0002;Recife;antigo.com.br;Site sem HTTPS\n",
                encoding="utf-8-sig",
            )
            registros = csv_formatado.ler_csv(caminho)
            categorias = {r["empresa"]: r["presenca"] for r in registros}
            self.assertEqual(
                categorias["Antigo Sem Site"],
                "a_confirmar",
                "CSV antigo sem prova no Detalhe não sustenta Sem site",
            )
            self.assertEqual(categorias["Antigo Insta"], "rede_social")
            self.assertEqual(categorias["Antigo Com Site"], "site_proprio")
            niveis = {r["empresa"]: r["oportunidade"] for r in registros}
            self.assertEqual(niveis["Antigo Com Site"], "morno")
            self.assertEqual(niveis["Antigo Sem Site"], "frio")


class TestTravaSemSite(unittest.TestCase):
    """A trava é de código: sem relato Maps+busca, "Sem site" não sai."""

    def test_json_sem_confirmacao_vira_a_confirmar(self):
        with tempfile.TemporaryDirectory() as pasta:
            dados = Path(pasta) / "dados.json"
            saida = Path(pasta) / "leads.csv"
            xlsx = Path(pasta) / "leads.xlsx"
            dados.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Sem Prova",
                            "whatsapp": "+55 81 90000-0001",
                            "site": "",
                            "localizacao": "Recife",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            resultado = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "planilha.py"),
                    "csv",
                    str(saida),
                    str(dados),
                    "--xlsx",
                    str(xlsx),
                    "--nao-abrir",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            info = json.loads(resultado.stdout)
            self.assertEqual(info["quentes"], 0)
            self.assertEqual(info["frios"], 1)
            self.assertEqual(info["presencas"], {"a_confirmar": 1})
            texto = saida.read_text(encoding="utf-8-sig")
            self.assertIn("A confirmar", texto)
            self.assertNotIn("Sem site;", texto)

    def test_json_com_confirmacao_mantem_sem_site(self):
        with tempfile.TemporaryDirectory() as pasta:
            dados = Path(pasta) / "dados.json"
            saida = Path(pasta) / "leads.csv"
            dados.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "Com Prova",
                            "whatsapp": "+55 81 90000-0002",
                            "site": "",
                            "localizacao": "Recife",
                            "confirmacao": "Maps 12/12/2026: ficha sem campo Site; busca web 12/12/2026: sem domínio próprio",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            resultado = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "planilha.py"),
                    "csv",
                    str(saida),
                    str(dados),
                    "--xlsx",
                    str(Path(pasta) / "leads.xlsx"),
                    "--nao-abrir",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            info = json.loads(resultado.stdout)
            self.assertEqual(info["quentes"], 1)
            self.assertEqual(info["presencas"], {"sem_presenca": 1})
            self.assertIn("Sem site", saida.read_text(encoding="utf-8-sig"))

    def test_confirmacao_precisa_citar_maps_e_busca(self):
        self.assertFalse(site_utils.confirmacao_sem_site_valida(""))
        self.assertFalse(site_utils.confirmacao_sem_site_valida("Maps sem campo Site"))
        self.assertFalse(site_utils.confirmacao_sem_site_valida("busca web sem domínio"))
        self.assertTrue(
            site_utils.confirmacao_sem_site_valida(
                "Maps 12/12: sem Site; busca web 12/12: sem domínio"
            )
        )

    def test_csv_novo_com_prova_no_detalhe_roundtrip(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "novo.csv"
            caminho.write_text(
                "Empresa;WhatsApp;Localização;Presença;Detalhe;Oportunidade\n"
                "Com Prova;+55 81 90000-0003;Recife;Sem site;"
                "Maps 12/12/2026: ficha sem Site, busca web 12/12/2026: sem domínio;Quente\n",
                encoding="utf-8-sig",
            )
            registros = csv_formatado.ler_csv(caminho)
            self.assertEqual(registros[0]["presenca"], "sem_presenca")
            self.assertEqual(registros[0]["oportunidade"], "quente")


class TestWhatsappSimples(unittest.TestCase):
    ENV_LIMPO = {
        "WHATSAPP_CHECK_API_URL": "",
        "WHATSAPP_CHECK_API_TOKEN": "",
        "WHATSAPP_CHECK_API_KEY": "",
        "GREEN_API_INSTANCE_ID": "",
        "GREEN_API_TOKEN": "",
    }

    def test_evidencia_publica_vira_whatsapp(self):
        with patch.dict(os.environ, self.ENV_LIMPO):
            resultado = check_whatsapp.verificar(
                "+55 81 90000-0000",
                url="",
                evidencia="https://wa.me/5581900000000 na bio",
            )
        self.assertTrue(resultado["verificado"])
        self.assertTrue(resultado["whatsapp"])
        self.assertEqual(resultado["status"], "whatsapp")
        self.assertEqual(resultado["fonte"], "evidencia")

    def test_evidencia_generica_nao_vale(self):
        with patch.dict(os.environ, self.ENV_LIMPO):
            resultado = check_whatsapp.verificar(
                "+55 81 90000-0000", url="", evidencia="achei no instagram"
            )
        self.assertFalse(resultado["verificado"])
        self.assertIsNone(resultado["whatsapp"])

    def test_url_green_api(self):
        self.assertEqual(
            check_whatsapp.montar_url_green("123", "tok"),
            "https://api.green-api.com/waInstance123/checkWhatsapp/tok",
        )
        self.assertEqual(check_whatsapp.montar_url_green("", "tok"), "")

    def test_validar_whatsapp_em_lote(self):
        with tempfile.TemporaryDirectory() as pasta:
            dados = Path(pasta) / "dados.json"
            saida = Path(pasta) / "validado.json"
            dados.write_text(
                json.dumps(
                    [
                        {
                            "empresa": "A",
                            "whatsapp": "+55 81 90000-0001",
                            "whatsapp_evidencia": "wa.me/5581900000001",
                        },
                        {"empresa": "B", "whatsapp": "+55 81 90000-0002"},
                        {"empresa": "C"},
                    ]
                ),
                encoding="utf-8",
            )
            env = {
                chave: valor
                for chave, valor in os.environ.items()
                if not chave.startswith(("WHATSAPP_CHECK", "GREEN_API"))
            }
            resultado = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "planilha.py"),
                    "validar-whatsapp",
                    str(dados),
                    "--saida",
                    str(saida),
                ],
                capture_output=True,
                text=True,
                check=True,
                env=env,
            )
            info = json.loads(resultado.stdout)
            self.assertEqual(info["whatsapp"], 1)
            self.assertEqual(info["nao_verificado"], 1)
            self.assertEqual(info["sem_telefone"], 1)
            self.assertEqual(info["por_fonte"].get("evidencia"), 1)
            validado = json.loads(saida.read_text(encoding="utf-8"))
            self.assertEqual(validado[0]["whatsapp_status"], "whatsapp")
            self.assertEqual(validado[1]["whatsapp_status"], "nao_verificado")


if __name__ == "__main__":
    unittest.main()
