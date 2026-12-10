#!/usr/bin/env python3
"""Gera e atualiza a planilha de prospeccao (abas Leads e Resumo) em XLSX.

Uso:
    python planilha.py criar saida.xlsx dados.json
    python planilha.py adicionar existente.xlsx dados.json [--saida copia.xlsx]

Regras:
- WhatsApp so fica verde quando o JSON traz whatsapp_evidencia preenchida.
- Site mostra apenas o dominio, em azul e clicavel. Sem site vira "Sem site".
- "adicionar" nunca altera o arquivo de entrada: grava em uma copia.
"""

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SHEET_LEADS = "Leads"
SHEET_RESUMO = "Resumo"
HEADERS = ["Empresa", "WhatsApp", "Site", "Diagnóstico"]
WIDTHS = [40, 22, 32, 52]
CSV_HEADERS = ["Empresa", "WhatsApp", "Localização", "Evidência", "Site", "Diagnóstico"]

HEADER_FILL = PatternFill("solid", fgColor="1F2937")
HEADER_FONT = Font(bold=True, color="FFFFFF")
GREEN_FILL = PatternFill("solid", fgColor="C6EFCE")
LINK_FONT = Font(color="0563C1", underline="single")
PLAIN_FONT = Font(color="000000")

SEM_SITE = "Sem site"


def normalizar_chave(texto):
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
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
    return texto.lower()


def apenas_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def carregar_registros(caminho):
    caminho = Path(caminho)
    if not caminho.is_file():
        raise SystemExit("Arquivo de dados nao encontrado: %s" % caminho)
    with caminho.open("r", encoding="utf-8-sig") as arquivo:
        dados = json.load(arquivo)
    if not isinstance(dados, list) or not dados:
        raise SystemExit("O JSON deve ser uma lista com pelo menos uma empresa.")
    campos = {"empresa", "whatsapp", "whatsapp_evidencia", "site", "diagnostico", "localizacao"}
    registros = []
    for item in dados:
        if not isinstance(item, dict):
            continue
        normalizado = {}
        for chave, valor in item.items():
            chave = normalizar_chave(chave)
            if chave == "nome":
                chave = "empresa"
            elif chave in {"site", "website", "url"}:
                chave = "site"
            elif chave in {"diagnostico", "motivo", "observacao"}:
                chave = "diagnostico"
            elif chave in {"evidencia", "whatsapp_evidencia"}:
                chave = "whatsapp_evidencia"
            elif chave in {"whatsapp", "telefone", "celular"}:
                chave = "whatsapp"
            elif chave in {"localizacao", "local", "endereco"}:
                chave = "localizacao"
            if chave in campos:
                normalizado[chave] = limpar(valor)
        empresa = texto_seguro(normalizado.get("empresa"))
        if not empresa:
            continue
        registros.append(
            {
                "empresa": empresa,
                "whatsapp": texto_seguro(normalizado.get("whatsapp")),
                "whatsapp_evidencia": limpar(normalizado.get("whatsapp_evidencia")),
                "site": extrair_dominio(normalizado.get("site")),
                "diagnostico": texto_seguro(normalizado.get("diagnostico")),
                "localizacao": texto_seguro(normalizado.get("localizacao")),
            }
        )
    if not registros:
        raise SystemExit("Nenhuma empresa valida encontrada no JSON.")
    return registros


def chaves_existentes(ws):
    nomes_telefones = set()
    nomes_sites = set()
    maior_linha = 1
    for linha in ws.iter_rows(min_row=2, max_col=4, values_only=True):
        empresa = normalizar_chave(limpar(linha[0] if linha else ""))
        if not empresa:
            continue
        maior_linha = ws.max_row
        telefone = apenas_digitos(limpar(linha[1] if len(linha) > 1 else ""))
        dominio = extrair_dominio(limpar(linha[2] if len(linha) > 2 else ""))
        nomes_telefones.add((empresa, telefone))
        nomes_sites.add((empresa, dominio))
    return nomes_telefones, nomes_sites, maior_linha


def estilizar_cabecalho(ws):
    for coluna, titulo in enumerate(HEADERS, start=1):
        celula = ws.cell(row=1, column=coluna, value=titulo)
        celula.fill = HEADER_FILL
        celula.font = HEADER_FONT
        celula.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(coluna)].width = WIDTHS[coluna - 1]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:D1"


def escrever_linha(ws, linha, registro):
    empresa = ws.cell(row=linha, column=1, value=registro["empresa"])
    empresa.font = PLAIN_FONT
    empresa.alignment = Alignment(wrap_text=True, vertical="top")

    whats = ws.cell(row=linha, column=2, value=registro["whatsapp"])
    whats.number_format = "@"
    whats.font = PLAIN_FONT
    whats.alignment = Alignment(vertical="top")
    if registro["whatsapp"] and registro["whatsapp_evidencia"]:
        whats.fill = GREEN_FILL

    site = ws.cell(row=linha, column=3)
    if registro["site"]:
        site.value = registro["site"]
        site.hyperlink = "https://" + registro["site"]
        site.font = LINK_FONT
    else:
        site.value = SEM_SITE
        site.font = PLAIN_FONT
    site.alignment = Alignment(vertical="top")

    diagnostico = registro["diagnostico"]
    if not diagnostico and not registro["site"]:
        diagnostico = SEM_SITE
    diag = ws.cell(row=linha, column=4, value=diagnostico)
    diag.font = PLAIN_FONT
    diag.alignment = Alignment(wrap_text=True, vertical="top")


def criar_resumo(wb):
    ws = wb.create_sheet(SHEET_RESUMO)
    ws["A1"] = "Resumo"
    ws["A1"].font = Font(bold=True, size=14)
    linhas = [
        (3, "Total de leads", "=COUNTA(Leads!A:A)-1", "0"),
        (4, "Leads sem site", '=COUNTIF(Leads!C:C,"Sem site")', "0"),
        (5, "Leads com site", "=B3-B4", "0"),
        (6, "% sem site", "=IF(B3=0,0,B4/B3)", "0.0%"),
    ]
    for linha, rotulo, formula, formato in linhas:
        ws.cell(row=linha, column=1, value=rotulo)
        valor = ws.cell(row=linha, column=2, value=formula)
        valor.number_format = formato
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 14
    return ws


def comando_criar(args):
    saida = Path(args.saida)
    if saida.suffix.lower() != ".xlsx":
        raise SystemExit("A saida precisa ter extensao .xlsx")
    if saida.exists():
        raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % saida)
    registros = carregar_registros(args.dados)

    wb = Workbook()
    ws = wb.active
    ws.title = SHEET_LEADS
    estilizar_cabecalho(ws)
    for indice, registro in enumerate(registros, start=2):
        escrever_linha(ws, indice, registro)
    criar_resumo(wb)

    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    resumo(saida, len(registros), 0, ws.max_row - 1)


def copia_disponivel(saida):
    if not saida.exists():
        return saida
    contador = 2
    while True:
        alternativa = saida.with_name("%s (%d)%s" % (saida.stem, contador, saida.suffix))
        if not alternativa.exists():
            return alternativa
        contador += 1


def comando_adicionar(args):
    entrada = Path(args.entrada)
    if not entrada.is_file():
        raise SystemExit("Arquivo nao encontrado: %s" % entrada)
    if entrada.suffix.lower() != ".xlsx":
        raise SystemExit("A planilha de entrada precisa ser .xlsx")
    registros = carregar_registros(args.dados)

    if args.saida:
        saida = Path(args.saida)
        if saida.resolve() == entrada.resolve():
            raise SystemExit("A saida nao pode ser o proprio arquivo de entrada.")
        if saida.exists():
            raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % saida)
    else:
        saida = copia_disponivel(entrada.with_name("%s - atualizada%s" % (entrada.stem, entrada.suffix)))

    wb = load_workbook(entrada)
    ws = wb[SHEET_LEADS] if SHEET_LEADS in wb.sheetnames else wb.worksheets[0]
    if normalizar_chave(limpar(ws["A1"].value)) != "empresa":
        raise SystemExit(
            "A planilha nao tem o cabecalho esperado (Empresa/WhatsApp/Site/Diagnostico). "
            "Use uma planilha gerada por esta skill."
        )

    nomes_telefones, nomes_sites, ultima_linha = chaves_existentes(ws)
    linha = ultima_linha + 1
    adicionadas = 0
    ignoradas = 0
    for registro in registros:
        nome = normalizar_chave(registro["empresa"])
        telefone = apenas_digitos(registro["whatsapp"])
        dominio = registro["site"]
        if (nome, telefone) in nomes_telefones or (nome, dominio) in nomes_sites:
            ignoradas += 1
            continue
        escrever_linha(ws, linha, registro)
        nomes_telefones.add((nome, telefone))
        nomes_sites.add((nome, dominio))
        linha += 1
        adicionadas += 1

    if SHEET_RESUMO not in wb.sheetnames:
        criar_resumo(wb)

    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)
    resumo(saida, adicionadas, ignoradas, ws.max_row - 1)


def _formatador():
    try:
        from csv_formatado import formatar_csv, gerar_xlsx, ler_csv
    except ImportError:
        raise SystemExit("Instale a dependencia: pip install openpyxl")
    return formatar_csv, gerar_xlsx, ler_csv


def escrever_csv(registros, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(CSV_HEADERS)
        for registro in registros:
            site = registro["site"] or "Sem site"
            diagnostico = registro["diagnostico"] or ("Sem site" if not registro["site"] else "")
            escritor.writerow(
                [
                    registro["empresa"],
                    registro["whatsapp"],
                    registro["localizacao"],
                    registro["whatsapp_evidencia"],
                    site,
                    diagnostico,
                ]
            )


def comando_csv(args):
    _, gerar_xlsx, _ = _formatador()
    saida = Path(args.saida)
    if saida.suffix.lower() != ".csv":
        raise SystemExit("A saida do CSV precisa ter extensao .csv")
    if saida.exists():
        raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % saida)

    xlsx = Path(args.xlsx) if args.xlsx else saida.with_suffix(".xlsx")
    if xlsx.suffix.lower() != ".xlsx":
        raise SystemExit("O XLSX de saida precisa ter extensao .xlsx")
    if xlsx.exists():
        raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % xlsx)

    registros = carregar_registros(args.dados)
    escrever_csv(registros, saida)
    gerar_xlsx(registros, xlsx)
    print(
        json.dumps(
            {
                "csv": str(saida),
                "xlsx": str(xlsx),
                "leads": len(registros),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def comando_formatar(args):
    formatar_csv, _, _ = _formatador()
    entrada = Path(args.entrada)
    if not entrada.is_file():
        raise SystemExit("Arquivo nao encontrado: %s" % entrada)
    if entrada.suffix.lower() != ".csv":
        raise SystemExit("A entrada precisa ser um arquivo .csv")
    formatar_csv(entrada, args.saida or None)


def comando_csv_adicionar(args):
    _, gerar_xlsx, ler_csv = _formatador()
    entrada = Path(args.entrada)
    if not entrada.is_file():
        raise SystemExit("Arquivo nao encontrado: %s" % entrada)
    if entrada.suffix.lower() != ".csv":
        raise SystemExit("A entrada precisa ser um arquivo .csv")

    if args.saida:
        saida = Path(args.saida)
        if saida.suffix.lower() != ".csv":
            raise SystemExit("A saida do CSV precisa ter extensao .csv")
        if saida.resolve() == entrada.resolve():
            raise SystemExit("A saida nao pode ser o proprio arquivo de entrada.")
        if saida.exists():
            raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % saida)
    else:
        saida = copia_disponivel(entrada.with_name("%s - atualizada%s" % (entrada.stem, entrada.suffix)))

    xlsx = Path(args.xlsx) if args.xlsx else saida.with_suffix(".xlsx")
    if xlsx.suffix.lower() != ".xlsx":
        raise SystemExit("O XLSX de saida precisa ter extensao .xlsx")
    if xlsx.exists():
        raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % xlsx)

    existentes = ler_csv(entrada)
    novos = carregar_registros(args.dados)
    chaves_telefone = {
        (normalizar_chave(registro["empresa"]), apenas_digitos(registro["whatsapp"]))
        for registro in existentes
    }
    chaves_site = {
        (normalizar_chave(registro["empresa"]), registro["site"]) for registro in existentes
    }
    adicionadas = 0
    ignoradas = 0
    for registro in novos:
        nome = normalizar_chave(registro["empresa"])
        telefone = apenas_digitos(registro["whatsapp"])
        if (nome, telefone) in chaves_telefone or (nome, registro["site"]) in chaves_site:
            ignoradas += 1
            continue
        existentes.append(registro)
        chaves_telefone.add((nome, telefone))
        chaves_site.add((nome, registro["site"]))
        adicionadas += 1

    escrever_csv(existentes, saida)
    gerar_xlsx(existentes, xlsx)
    print(
        json.dumps(
            {
                "csv": str(saida),
                "xlsx": str(xlsx),
                "adicionadas": adicionadas,
                "ignoradas_duplicadas": ignoradas,
                "total_no_csv": len(existentes),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def resumo(caminho, adicionadas, ignoradas, total):
    dados = {
        "arquivo": str(caminho),
        "adicionadas": adicionadas,
        "ignoradas_duplicadas": ignoradas,
        "total_na_planilha": total,
    }
    print(json.dumps(dados, ensure_ascii=False, indent=2))


def principal():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Planilha de prospeccao de sites")
    sub = parser.add_subparsers(dest="comando", required=True)

    criar = sub.add_parser("criar", help="Cria uma planilha nova com os leads do JSON")
    criar.add_argument("saida")
    criar.add_argument("dados")
    criar.set_defaults(funcao=comando_criar)

    adicionar = sub.add_parser("adicionar", help="Acrescenta leads a uma copia da planilha existente")
    adicionar.add_argument("entrada")
    adicionar.add_argument("dados")
    adicionar.add_argument("--saida", default="")
    adicionar.set_defaults(funcao=comando_adicionar)

    csv_novo = sub.add_parser("csv", help="Cria CSV e XLSX formatado a partir do JSON")
    csv_novo.add_argument("saida")
    csv_novo.add_argument("dados")
    csv_novo.add_argument("--xlsx", default="")
    csv_novo.set_defaults(funcao=comando_csv)

    formatar = sub.add_parser("formatar", help="Formata um CSV existente em XLSX colorido")
    formatar.add_argument("entrada")
    formatar.add_argument("--saida", default="")
    formatar.set_defaults(funcao=comando_formatar)

    csv_adicionar = sub.add_parser("csv-adicionar", help="Acrescenta leads a uma copia do CSV existente")
    csv_adicionar.add_argument("entrada")
    csv_adicionar.add_argument("dados")
    csv_adicionar.add_argument("--saida", default="")
    csv_adicionar.add_argument("--xlsx", default="")
    csv_adicionar.set_defaults(funcao=comando_csv_adicionar)

    args = parser.parse_args()
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        raise SystemExit("Instale a dependencia: pip install openpyxl")
    args.funcao(args)


if __name__ == "__main__":
    principal()
