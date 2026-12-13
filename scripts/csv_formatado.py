#!/usr/bin/env python3
"""Formata um CSV de prospeccao em um XLSX compacto e colorido.

Uso:
    python csv_formatado.py entrada.csv [saida.xlsx] [--somente-sem-site] [--nao-abrir]

Regras de cor:
- Cabecalho preto com letra branca.
- WhatsApp confirmado ou com evidencia publica: verde forte.
- WhatsApp sem confirmacao: normal.
- Presenca e Oportunidade pintadas pelo nivel: quente vermelho, morno ambar,
  frio cinza.
- Nao existe coluna de evidencia na saida; ela so valida o WhatsApp.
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

from site_utils import (
    CATEGORIAS_SEM_SITE,
    ROTULO_OPORTUNIDADE,
    ROTULOS,
    classificar_presenca,
    confirmacao_sem_site_valida,
    presenca_por_categoria,
    detalhe_do_lead,
    normalizar_status_whatsapp,
    oportunidade_do_lead,
    proteger_csv,
    whatsapp_confirmado,
)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    raise SystemExit("Instale a dependencia: pip install openpyxl")

HEADERS = [
    "Empresa",
    "WhatsApp",
    "Localização",
    "Presença",
    "Detalhe",
    "Oportunidade",
]
WIDTHS = [27, 17, 24, 22, 26, 13]

BLACK = "000000"
GREEN = "00B050"
RED = "C00000"
AMBER = "ED7D31"
GRAY = "A6A6A6"
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
GREEN_FILL = PatternFill("solid", fgColor=GREEN)
GREEN_FONT = Font(color="FFFFFF", bold=True, size=9.5)
RED_FILL = PatternFill("solid", fgColor=RED)
RED_FONT = Font(color="FFFFFF", bold=True, size=9.5)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

# Vermelho = quente, o lead que compra site. Ambar = refacao. Cinza = frio.
CORES_OPORTUNIDADE = {"quente": RED, "morno": AMBER, "frio": GRAY}

ALIASES = {
    "empresa": {"empresa", "nome", "nome fantasia", "nome fantasia empresa", "cliente"},
    "whatsapp_nome": {"nome whatsapp", "whatsapp nome"},
    "whatsapp": {"whatsapp", "telefone", "celular", "fone", "tel", "telefone whatsapp"},
    "whatsapp_status": {
        "whatsapp status",
        "status whatsapp",
        "status do whatsapp",
        "validacao whatsapp",
        "whatsapp validado",
        "status",
    },
    "localizacao": {"localizacao", "local", "endereco", "cidade", "bairro"},
    "presenca": {"presenca", "presenca digital", "categoria", "tipo de site"},
    "detalhe": {"detalhe", "detalhes"},
    "oportunidade": {"oportunidade", "temperatura", "prioridade"},
    "evidencia": {
        "evidencia",
        "evidencia whatsapp",
        "whatsapp evidencia",
        "link whatsapp",
        "fonte whatsapp",
    },
    "site": {"site", "website", "url", "dominio"},
    "diagnostico": {"diagnostico", "motivo", "observacao"},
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
    """Mesma proteção do CSV, para o XLSX mostrar exatamente o mesmo texto."""
    return proteger_csv(valor)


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


ROTULO_PARA_CATEGORIA = {
    normalizar_chave(rotulo): categoria for categoria, rotulo in ROTULOS.items()
}


def presenca_da_linha(site, detalhe, rotulo):
    """Presenca de uma linha de CSV, nova (Presença/Detalhe) ou antiga (Site).

    O domínio pode estar na coluna Site de um CSV antigo ou na coluna Detalhe
    de um CSV novo. Quando nenhuma das duas tem domínio, vale o rótulo escrito.
    "Sem site" só se sustenta com prova: o Detalhe precisa relatar verificação
    no Maps E na busca web. Sem esse relato, o lead vira `a_confirmar` (frio),
    para nenhuma planilha carimbar ausência de site por suposição.
    """
    presenca = classificar_presenca(site or detalhe)
    categoria = ROTULO_PARA_CATEGORIA.get(normalizar_chave(rotulo))
    if presenca.categoria != "sem_presenca":
        return presenca
    if categoria and categoria not in {"sem_presenca", "a_confirmar"}:
        return presenca_por_categoria(categoria)
    if confirmacao_sem_site_valida(detalhe):
        return presenca
    return presenca_por_categoria("a_confirmar")


def ler_csv(caminho, somente_sem_site=False):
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
        detalhe = valor("detalhe")
        presenca = presenca_da_linha(valor("site"), detalhe, valor("presenca"))
        if somente_sem_site and presenca.categoria not in CATEGORIAS_SEM_SITE:
            continue
        diagnostico = valor("diagnostico")
        if normalizar_chave(diagnostico) in {"sem site", "sem site proprio"}:
            diagnostico = ""
        registros.append(
            {
                "empresa": empresa,
                "whatsapp": texto_seguro(valor("whatsapp")),
                "whatsapp_nome": texto_seguro(valor("whatsapp_nome")),
                "whatsapp_status": normalizar_status_whatsapp(valor("whatsapp_status")),
                "localizacao": texto_seguro(valor("localizacao")),
                "whatsapp_evidencia": texto_seguro(valor("evidencia")),
                "site": presenca.dominio,
                "presenca": presenca.categoria,
                "rotulo": presenca.rotulo,
                "detalhe": texto_seguro(detalhe or detalhe_do_lead(presenca, diagnostico)),
                "oportunidade": oportunidade_do_lead(presenca, diagnostico),
                "diagnostico": diagnostico,
            }
        )
    if not registros:
        raise SystemExit("Nenhuma linha aproveitavel encontrada no CSV.")
    return registros


def criar_resumo(wb, whatsapp_validado, presencas=None):
    """Resumo com distribuição real. Nada aqui é 100% por construção."""
    ws = wb.create_sheet("Resumo")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 16
    ws["A1"] = "Resumo"
    ws["A1"].font = Font(bold=True, size=16, color="404040")
    ws.merge_cells("A1:B1")

    linhas = [
        (3, "Total de leads", "=COUNTA(Leads!A:A)-1", "0"),
        (4, "Quentes (sem site próprio)", '=COUNTIF(Leads!F:F,"Quente")', "0"),
        (5, "Mornos (site fraco ou com defeito)", '=COUNTIF(Leads!F:F,"Morno")', "0"),
        (6, "Frios (site próprio ou a confirmar)", '=COUNTIF(Leads!F:F,"Frio")', "0"),
        (7, "WhatsApp validado", whatsapp_validado, "0"),
        (8, "% quentes", "=IF(B3=0,0,B4/B3)", "0.0%"),
    ]
    for linha, rotulo, formula, formato in linhas:
        ws.cell(row=linha, column=1, value=rotulo).font = Font(color="404040")
        celula = ws.cell(row=linha, column=2, value=formula)
        celula.number_format = formato
        celula.font = Font(bold=True, color="404040")
        celula.alignment = Alignment(horizontal="center")

    proxima = 10
    if presencas:
        ws.cell(row=proxima, column=1, value="Presença digital").font = Font(
            bold=True, color="404040"
        )
        proxima += 1
        for categoria, total in sorted(presencas.items(), key=lambda par: -par[1]):
            ws.cell(row=proxima, column=1, value=ROTULOS.get(categoria, categoria)).font = Font(
                color="404040", size=9.5
            )
            celula = ws.cell(row=proxima, column=2, value=total)
            celula.font = Font(color="404040", size=9.5)
            celula.alignment = Alignment(horizontal="center")
            proxima += 1
        proxima += 1

    nota = ws.cell(
        row=proxima,
        column=1,
        value=(
            "Retrato de %s. A categoria é derivada do domínio encontrado. "
            '"Sem site" só aparece com confirmação externa relatada no Detalhe '
            "(Google Maps e busca web); sem esse relato, o lead sai como "
            '"A confirmar" (frio). Evidência de WhatsApp é pública, não '
            "confirmação oficial." % date.today().strftime("%d/%m/%Y")
        ),
    )
    nota.font = Font(size=9, italic=True, color="7F7F7F")
    ws.merge_cells(start_row=proxima, start_column=1, end_row=proxima, end_column=2)
    nota.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[proxima].height = 48


def estimar_linhas(texto, largura, tamanho_fonte):
    if not texto:
        return 1
    fator = max(0.7, 10.0 / tamanho_fonte)
    caracteres_por_linha = max(8, int(largura * fator))
    return max(1, math.ceil(len(str(texto)) / caracteres_por_linha))


def _presenca_do_item(item):
    """Presenca de um registro, respeitando a categoria quando ela já veio."""
    categoria = item.get("presenca")
    if categoria in ROTULOS:
        return presenca_por_categoria(categoria, limpar(item.get("site")))
    return classificar_presenca(item.get("site") or item.get("detalhe"))


def gerar_xlsx(registros, saida):
    saida = Path(saida)
    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.sheet_view.showGridLines = False

    incluir_nome = any(r.get("whatsapp_nome") for r in registros)
    titulos = HEADERS + (["Nome WhatsApp"] if incluir_nome else [])
    larguras = WIDTHS + ([26] if incluir_nome else [])
    for coluna, titulo in enumerate(titulos, start=1):
        celula = ws.cell(row=1, column=coluna, value=titulo)
        celula.fill = PatternFill("solid", fgColor=BLACK)
        celula.font = HEADER_FONT
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celula.border = BORDER
        ws.column_dimensions[get_column_letter(coluna)].width = larguras[coluna - 1]
    ws.row_dimensions[1].height = 22

    whatsapp_validado = 0
    presencas = {}
    for indice, item in enumerate(registros, start=2):
        empresa = texto_seguro(item.get("empresa"))
        whatsapp = texto_seguro(item.get("whatsapp"))
        localizacao = texto_seguro(local_compacto(item.get("localizacao")))
        evidencia = limpar(item.get("whatsapp_evidencia"))
        confirmado = whatsapp_confirmado(
            whatsapp, item.get("whatsapp_status"), evidencia
        )
        if confirmado:
            whatsapp_validado += 1

        presenca = _presenca_do_item(item)
        diagnostico = limpar(item.get("diagnostico"))
        categoria = presenca.categoria
        presencas[categoria] = presencas.get(categoria, 0) + 1
        rotulo = presenca.rotulo
        detalhe = texto_seguro(
            item.get("detalhe") or detalhe_do_lead(presenca, diagnostico)
        )
        nivel = item.get("oportunidade") or oportunidade_do_lead(presenca, diagnostico)
        cor = CORES_OPORTUNIDADE.get(nivel, RED)
        fill_nivel = PatternFill("solid", fgColor=cor)

        celula = ws.cell(row=indice, column=1, value=empresa)
        celula.font = Font(color="000000", size=9.5)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER

        celula = ws.cell(row=indice, column=2, value=whatsapp)
        celula.number_format = "@"
        celula.alignment = Alignment(horizontal="center", vertical="center")
        celula.border = BORDER
        if confirmado:
            celula.fill = GREEN_FILL
            celula.font = GREEN_FONT
        else:
            celula.font = Font(color="000000", size=9.5)

        celula = ws.cell(row=indice, column=3, value=localizacao)
        celula.font = Font(color="000000", size=9)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER

        celula = ws.cell(row=indice, column=4, value=rotulo)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER
        celula.fill = fill_nivel
        celula.font = Font(color="FFFFFF", bold=True, size=9)

        celula = ws.cell(row=indice, column=5, value=detalhe)
        celula.alignment = Alignment(vertical="center", wrap_text=True)
        celula.border = BORDER
        celula.font = Font(color="000000", size=9)

        celula = ws.cell(
            row=indice, column=6, value=ROTULO_OPORTUNIDADE.get(nivel, "Quente")
        )
        celula.alignment = Alignment(horizontal="center", vertical="center")
        celula.border = BORDER
        celula.fill = fill_nivel
        celula.font = RED_FONT

        nome = texto_seguro(item.get("whatsapp_nome"))
        if incluir_nome:
            celula = ws.cell(row=indice, column=7, value=nome)
            celula.font = Font(color="000000", size=9)
            celula.alignment = Alignment(vertical="center", wrap_text=True)
            celula.border = BORDER

        linhas = max(
            estimar_linhas(nome, larguras[6], 9) if incluir_nome else 1,
            estimar_linhas(empresa, WIDTHS[0], 9.5),
            estimar_linhas(localizacao, WIDTHS[2], 9),
            estimar_linhas(rotulo, WIDTHS[3], 9),
            estimar_linhas(detalhe, WIDTHS[4], 9),
        )
        ws.row_dimensions[indice].height = min(64, max(24, linhas * 12 + 4))

    ultima = len(registros) + 1
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(titulos))}{ultima}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    criar_resumo(wb, whatsapp_validado, presencas)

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


def formatar_csv(entrada, saida=None, abrir=True, somente_sem_site=False):
    entrada = Path(entrada)
    registros = ler_csv(entrada, somente_sem_site=somente_sem_site)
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
    niveis = {nivel: 0 for nivel in ROTULO_OPORTUNIDADE}
    for item in registros:
        nivel = item.get("oportunidade")
        if nivel in niveis:
            niveis[nivel] += 1
    resumo = {
        "csv": str(entrada),
        "xlsx": str(saida),
        "leads": len(registros),
        "quentes": niveis["quente"],
        "mornos": niveis["morno"],
        "frios": niveis["frio"],
        "whatsapp_validado": sum(
            1
            for item in registros
            if whatsapp_confirmado(
                item.get("whatsapp"),
                item.get("whatsapp_status"),
                item.get("whatsapp_evidencia"),
            )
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
    parser.add_argument(
        "--somente-sem-site",
        action="store_true",
        help="Mantem apenas as categorias quentes (sem site proprio)",
    )
    args = parser.parse_args()
    formatar_csv(
        args.entrada,
        args.saida,
        abrir=not args.nao_abrir,
        somente_sem_site=args.somente_sem_site,
    )


if __name__ == "__main__":
    principal()
