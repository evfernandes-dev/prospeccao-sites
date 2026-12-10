#!/usr/bin/env python3
"""Formata um CSV de prospeccao em um XLSX compacto e colorido.

Uso:
    python csv_formatado.py entrada.csv [saida.xlsx] [--nao-abrir]

Regras de cor:
- Cabecalho preto com letra branca.
- WhatsApp com evidencia publica: verde forte.
- WhatsApp sem evidencia: normal.
- Site e Diagnostico: vermelho forte quando nao ha site funcional.
"""

import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    raise SystemExit("Instale a dependencia: pip install openpyxl")

HEADERS = ["Empresa", "WhatsApp", "Localização", "Evidência", "Site", "Diagnóstico"]
WIDTHS = [27, 17, 26, 38, 24, 16]

BLACK = "000000"
GREEN = "00B050"
RED = "C00000"
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
GREEN_FILL = PatternFill("solid", fgColor=GREEN)
GREEN_FONT = Font(color="FFFFFF", bold=True, size=9.5)
RED_FILL = PatternFill("solid", fgColor=RED)
RED_FONT = Font(color="FFFFFF", bold=True, size=9.5)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

ALIASES = {
    "empresa": {"empresa", "nome", "nome fantasia", "nome fantasia empresa", "cliente"},
    "whatsapp": {"whatsapp", "telefone", "celular", "fone", "tel", "telefone whatsapp"},
    "localizacao": {"localizacao", "local", "endereco", "cidade", "bairro"},
    "evidencia": {
        "evidencia",
        "evidencia whatsapp",
        "whatsapp evidencia",
        "link whatsapp",
        "fonte whatsapp",
    },
    "site": {"site", "website", "url", "dominio"},
    "diagnostico": {"diagnostico", "motivo", "observacao", "status"},
}

SITES_NAO_PROPRIOS = {
    "instagram.com",
    "facebook.com",
    "linktr.ee",
    "linkr.bio",
    "wa.me",
    "wa.link",
    "w.app",
    "api.whatsapp.com",
    "contate.me",
    "bit.ly",
    "ifood.com.br",
    "doctoralia.com.br",
    "tiktok.com",
    "youtube.com",
    "linkedin.com",
}


def normalizar_chave(texto):
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.replace("_", " ").replace("/", " ")
    return re.sub(r"\s+", " ", texto).strip().lower()


def limpar(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def texto_seguro(valor):
    texto = limpar(valor)
    if texto.startswith("="):
        texto = "'" + texto
    return texto


def extrair_dominio(site):
    texto = limpar(site)
    if not texto or normalizar_chave(texto) in {"sem site", "nao tem site", "-"}:
        return ""
    texto = re.sub(r"^[a-z]+://", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"^www\.", "", texto, flags=re.IGNORECASE)
    texto = re.split(r"[/?#]", texto, maxsplit=1)[0].strip().rstrip(".")
    if "." not in texto or " " in texto:
        return ""
    texto = texto.lower()
    if texto in SITES_NAO_PROPRIOS:
        return ""
    return texto


def evidencia_curta(texto):
    texto = limpar(texto)
    if not texto:
        return ""
    encontrado = re.match(r"(https?://\S+)", texto)
    return encontrado.group(1) if encontrado else texto


def local_compacto(texto):
    valor = limpar(texto)
    valor = valor.replace("Shopping RioMar Recife — ", "RioMar · ")
    valor = valor.replace("Shopping RioMar Recife - ", "RioMar · ")
    valor = valor.replace("RioMar Trade Center — ", "Trade Center · ")
    valor = valor.replace("RioMar Trade Center - ", "Trade Center · ")
    valor = valor.replace(
        "Torres 2 e 4 (salas 1201/1202 e 2202)",
        "Torres 2/4 · sl. 1201/1202 e 2202",
    )
    valor = valor.replace("sala ", "sl. ").replace("salas ", "sls. ")
    return valor


def copia_disponivel(saida):
    if not saida.exists():
        return saida
    contador = 2
    while True:
        alternativa = saida.with_name("%s (%d)%s" % (saida.stem, contador, saida.suffix))
        if not alternativa.exists():
            return alternativa
        contador += 1


def detectar_delimitador(caminho):
    try:
        amostra = caminho.read_text(encoding="utf-8-sig")[:8192]
    except OSError:
        return ";"
    contagens = {";": 0, ",": 0, "\t": 0}
    for linha in amostra.splitlines()[:10]:
        for delimitador in contagens:
            contagens[delimitador] += linha.count(delimitador)
    escolhido = max(contagens, key=lambda delimitador: (contagens[delimitador], delimitador == ";"))
    return escolhido if contagens[escolhido] else ";"


def mapear_cabecalho(linha):
    mapa = {}
    for indice, titulo in enumerate(linha):
        chave = normalizar_chave(titulo)
        for campo, aliases in ALIASES.items():
            if chave in aliases:
                mapa[campo] = indice
                break
    return mapa


def ler_csv(caminho):
    caminho = Path(caminho)
    if not caminho.is_file():
        raise SystemExit("CSV nao encontrado: %s" % caminho)
    delimitador = detectar_delimitador(caminho)
    with caminho.open("r", encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.reader(arquivo, delimiter=delimitador))
    linhas = [linha for linha in linhas if any(limpar(celula) for celula in linha)]
    if not linhas:
        raise SystemExit("CSV vazio: %s" % caminho)

    indice_cabecalho = None
    mapa = {}
    for indice, linha in enumerate(linhas[:10]):
        candidato = mapear_cabecalho(linha)
        if "empresa" in candidato and len(candidato) >= 2:
            indice_cabecalho = indice
            mapa = candidato
            break
    if indice_cabecalho is None:
        mapa = mapear_cabecalho(linhas[0])
        if "empresa" not in mapa:
            raise SystemExit(
                "CSV sem coluna de empresa. Use um cabecalho com Empresa ou Nome."
            )
        indice_cabecalho = 0

    registros = []
    for linha in linhas[indice_cabecalho + 1 :]:
        def valor(campo):
            indice = mapa.get(campo)
            if indice is None or indice >= len(linha):
                return ""
            return limpar(linha[indice])

        empresa = texto_seguro(valor("empresa"))
        if not empresa:
            continue
        site = extrair_dominio(valor("site"))
        diagnostico = texto_seguro(valor("diagnostico"))
        if not site and not diagnostico:
            diagnostico = "Sem site"
        registros.append(
            {
                "empresa": empresa,
                "whatsapp": texto_seguro(valor("whatsapp")),
                "localizacao": texto_seguro(valor("localizacao")),
                "whatsapp_evidencia": texto_seguro(valor("evidencia")),
                "site": site,
                "diagnostico": diagnostico,
            }
        )
    if not registros:
        raise SystemExit("Nenhuma linha valida encontrada no CSV.")
    return registros


def criar_resumo(wb):
    ws = wb.create_sheet("Resumo")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 16
    ws["A1"] = "Resumo"
    ws["A1"].font = Font(bold=True, size=16, color="404040")
    ws.merge_cells("A1:B1")

    linhas = [
        (3, "Total de leads", "=COUNTA(Leads!A:A)-1", "0"),
        (4, "Leads sem site", '=COUNTIF(Leads!E:E,"Sem site")', "0"),
        (5, "Sites fora do ar", '=COUNTIF(Leads!F:F,"*fora do ar*")', "0"),
        (
            6,
            "WhatsApp com evidência pública",
            '=COUNTIFS(Leads!B:B,"?*",Leads!D:D,"?*")-1',
            "0",
        ),
        (7, "% sem site funcional", "=IF(B3=0,0,(B4+B5)/B3)", "0.0%"),
    ]
    for linha, rotulo, formula, formato in linhas:
        ws.cell(row=linha, column=1, value=rotulo).font = Font(color="404040")
        celula = ws.cell(row=linha, column=2, value=formula)
        celula.number_format = formato
        celula.font = Font(bold=True, color="404040")
        celula.alignment = Alignment(horizontal="center")

    ws["A9"] = (
        "Retrato de %s. Dados públicos; evidência de WhatsApp não é confirmação oficial."
        % date.today().strftime("%d/%m/%Y")
    )
    ws["A9"].font = Font(size=9, italic=True, color="7F7F7F")
    ws.merge_cells("A9:B9")
    ws["A9"].alignment = Alignment(wrap_text=True, vertical="top")


def estimar_linhas(texto, largura, tamanho_fonte):
    if not texto:
        return 1
    fator = max(0.7, 10.0 / tamanho_fonte)
    caracteres_por_linha = max(8, int(largura * fator))
    return max(1, math.ceil(len(str(texto)) / caracteres_por_linha))


def gerar_xlsx(registros, saida):
    saida = Path(saida)
    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.sheet_view.showGridLines = False

    for coluna, titulo in enumerate(HEADERS, start=1):
        celula = ws.cell(row=1, column=coluna, value=titulo)
        celula.fill = PatternFill("solid", fgColor=BLACK)
        celula.font = HEADER_FONT
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celula.border = BORDER
        ws.column_dimensions[get_column_letter(coluna)].width = WIDTHS[coluna - 1]
    ws.row_dimensions[1].height = 22

    for indice, item in enumerate(registros, start=2):
        empresa = texto_seguro(item.get("empresa"))
        whatsapp = texto_seguro(item.get("whatsapp"))
        localizacao = local_compacto(item.get("localizacao"))
        evidencia = evidencia_curta(item.get("whatsapp_evidencia"))
        site = extrair_dominio(item.get("site"))
        diagnostico = texto_seguro(item.get("diagnostico"))
        if not site and not diagnostico:
            diagnostico = "Sem site"

        celula = ws.cell(row=indice, column=1, value=empresa)
        celula.font = Font(color="000000", size=9.5)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER

        celula = ws.cell(row=indice, column=2, value=whatsapp)
        celula.number_format = "@"
        celula.alignment = Alignment(horizontal="center", vertical="center")
        celula.border = BORDER
        if whatsapp and evidencia:
            celula.fill = GREEN_FILL
            celula.font = GREEN_FONT
        else:
            celula.font = Font(color="000000", size=9.5)

        celula = ws.cell(row=indice, column=3, value=localizacao)
        celula.font = Font(color="000000", size=9)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER

        celula = ws.cell(row=indice, column=4, value=evidencia)
        celula.font = Font(color="404040", size=8)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER

        sem_site_funcional = (not site) or bool(diagnostico)
        celula = ws.cell(row=indice, column=5, value=site if site else "Sem site")
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER
        if sem_site_funcional:
            celula.fill = RED_FILL
            celula.font = Font(
                color="FFFFFF",
                bold=True,
                size=9,
                underline="single" if site else None,
            )
            if site:
                celula.hyperlink = "https://" + site
        else:
            celula.font = Font(color="0563C1", underline="single", size=9)
            if site:
                celula.hyperlink = "https://" + site

        celula = ws.cell(row=indice, column=6, value=diagnostico)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER
        if sem_site_funcional:
            celula.fill = RED_FILL
            celula.font = RED_FONT
        else:
            celula.font = Font(color="000000", size=9.5)

        linhas = max(
            estimar_linhas(empresa, WIDTHS[0], 9.5),
            estimar_linhas(localizacao, WIDTHS[2], 9),
            estimar_linhas(evidencia, WIDTHS[3], 8),
            estimar_linhas(site or "Sem site", WIDTHS[4], 9),
            estimar_linhas(diagnostico, WIDTHS[5], 9.5),
        )
        ws.row_dimensions[indice].height = min(64, max(24, linhas * 12 + 4))

    ultima = len(registros) + 1
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:F%d" % ultima
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    criar_resumo(wb)

    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    return saida


def abrir_arquivo(caminho):
    try:
        if os.name == "nt":
            os.startfile(str(caminho))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(caminho)])
        else:
            subprocess.Popen(["xdg-open", str(caminho)])
        return True
    except Exception as exc:
        print("Aviso: nao foi possivel abrir o arquivo: %s" % exc, file=sys.stderr)
        return False


def formatar_csv(entrada, saida=None, abrir=True):
    entrada = Path(entrada)
    registros = ler_csv(entrada)
    if saida is None:
        saida = copia_disponivel(entrada.with_name(entrada.stem + " - formatado.xlsx"))
    else:
        saida = Path(saida)
        if saida.suffix.lower() != ".xlsx":
            raise SystemExit("A saida formatada precisa ter extensao .xlsx")
        if saida.exists():
            raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % saida)
    gerar_xlsx(registros, saida)
    if abrir:
        abrir_arquivo(saida)
    resumo = {
        "csv": str(entrada),
        "xlsx": str(saida),
        "leads": len(registros),
        "sem_site": sum(1 for item in registros if not item.get("site")),
        "sites_fora_do_ar": sum(
            1 for item in registros if "fora do ar" in normalizar_chave(item.get("diagnostico"))
        ),
        "whatsapp_validado": sum(
            1 for item in registros if item.get("whatsapp") and item.get("whatsapp_evidencia")
        ),
    }
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return saida


def principal():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Formata CSV de prospeccao em XLSX colorido")
    parser.add_argument("entrada", help="CSV de entrada")
    parser.add_argument("saida", nargs="?", help="XLSX de saida (opcional)")
    parser.add_argument("--nao-abrir", action="store_true", help="Nao abrir o XLSX no Excel")
    args = parser.parse_args()
    formatar_csv(args.entrada, args.saida, abrir=not args.nao_abrir)


if __name__ == "__main__":
    principal()
