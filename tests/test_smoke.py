import csv
import io
import json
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
            self.assertEqual(
                wb["Resumo"]["B6"].value,
                '=COUNTIFS(Leads!B:B,"?*",Leads!D:D,"?*")-1',
            )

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
                    if ws.cell(row=linha, column=5).fill.fgColor.rgb == "00C00000"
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

    def test_csv_e_xlsx_mostram_sem_site_para_rede_social(self):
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
            self.assertNotIn("instagram.com", texto_csv)
            linhas = list(csv.reader(io.StringIO(texto_csv), delimiter=";"))
            self.assertEqual(linhas[1][4], "Sem site")
            self.assertEqual(linhas[1][5], "Sem site")

            from openpyxl import load_workbook

            ws = load_workbook(xlsx_saida)["Leads"]
            self.assertEqual(ws["E2"].value, "Sem site")
            self.assertEqual(ws["F2"].value, "Sem site")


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


if __name__ == "__main__":
    unittest.main()
