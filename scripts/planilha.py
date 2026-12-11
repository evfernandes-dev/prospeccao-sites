#!/usr/bin/env python3
"""Gera e atualiza CSV de prospeccao somente de empresas sem site e XLSX colorido.

Uso:
    python planilha.py csv saida.csv dados.json [--xlsx saida.xlsx] [--nao-abrir]
    python planilha.py formatar entrada.csv [--saida saida.xlsx] [--nao-abrir]
    python planilha.py csv-adicionar entrada.csv dados.json [--saida copia.csv] [--xlsx copia.xlsx] [--nao-abrir]

Regras:
- A skill aceita somente leads sem site proprio; quem tem site e descartado.
- O Site sai sempre como "SEM SITE" e o Diagnostico como "Sem site".
- A evidencia de WhatsApp fica interna: vale para validar e pintar de verde,
  mas nao vira coluna no CSV/XLSX.
- O CSV e o arquivo de dados, sem cor.
- O XLSX e a versao visual, aberta no Excel por padrao.
- O arquivo de entrada nunca e alterado no incremento.
"""

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

from site_utils import (
    DIAGNOSTICO_SEM_SITE,
    SEM_SITE,
    extrair_dominio,
    normalizar_status_whatsapp,
    whatsapp_confirmado,
)

CSV_HEADERS = ["Empresa", "WhatsApp", "Localização", "Site", "Diagnóstico"]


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


def proteger_csv(valor):
    texto = limpar(valor)
    if not texto:
        return ""
    primeiro = texto[0]
    if primeiro in ("=", "@", "\t", "\r", "\n"):
        return "'" + texto
    if primeiro == "+":
        digitos = sum(1 for caractere in texto if caractere.isdigit())
        if texto.count("+") == 1 and digitos >= 8 and re.fullmatch(r"\+\d[\d\s()./-]*", texto):
            return texto
        return "'" + texto
    if primeiro == "-":
        return "'" + texto
    return texto


def apenas_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def whatsapp_validado(registros):
    return sum(
        1
        for registro in registros
        if whatsapp_confirmado(
            registro.get("whatsapp"),
            registro.get("whatsapp_status"),
            registro.get("whatsapp_evidencia"),
        )
    )




def copia_disponivel(saida):
    if not saida.exists():
        return saida
    contador = 2
    while True:
        alternativa = saida.with_name("%s (%d)%s" % (saida.stem, contador, saida.suffix))
        if not alternativa.exists():
            return alternativa
        contador += 1


def _carregar_registros(caminho):
    caminho = Path(caminho)
    if not caminho.is_file():
        raise SystemExit("Arquivo de dados nao encontrado: %s" % caminho)
    with caminho.open("r", encoding="utf-8-sig") as arquivo:
        dados = json.load(arquivo)
    if not isinstance(dados, list) or not dados:
        raise SystemExit("O JSON deve ser uma lista com pelo menos uma empresa.")

    campos = {
        "empresa",
        "whatsapp",
        "whatsapp_status",
        "whatsapp_evidencia",
        "site",
        "diagnostico",
        "localizacao",
    }
    registros = []
    descartados = 0
    for item in dados:
        if not isinstance(item, dict):
            continue
        normalizado = {}
        for chave, valor in item.items():
            chave = normalizar_chave(chave)
            if chave in {"nome", "nome fantasia", "nome fantasia empresa"}:
                chave = "empresa"
            elif chave in {"site", "website", "url"}:
                chave = "site"
            elif chave in {"diagnostico", "motivo", "observacao"}:
                chave = "diagnostico"
            elif chave in {"evidencia", "evidencia whatsapp", "whatsapp evidencia"}:
                chave = "whatsapp_evidencia"
            elif chave in {
                "whatsapp status",
                "status whatsapp",
                "status do whatsapp",
                "validacao whatsapp",
                "whatsapp validado",
                "status",
            }:
                chave = "whatsapp_status"
            elif chave in {"whatsapp", "telefone", "celular", "telefone whatsapp"}:
                chave = "whatsapp"
            elif chave in {"localizacao", "local", "endereco"}:
                chave = "localizacao"
            if chave in campos:
                normalizado[chave] = limpar(valor)
        empresa = texto_seguro(normalizado.get("empresa"))
        if not empresa:
            continue
        if extrair_dominio(normalizado.get("site")):
            descartados += 1
            continue
        registros.append(
            {
                "empresa": empresa,
                "whatsapp": texto_seguro(normalizado.get("whatsapp")),
                "whatsapp_status": normalizar_status_whatsapp(
                    normalizado.get("whatsapp_status")
                ),
                "whatsapp_evidencia": limpar(normalizado.get("whatsapp_evidencia")),
                "site": "",
                "diagnostico": DIAGNOSTICO_SEM_SITE,
                "localizacao": texto_seguro(normalizado.get("localizacao")),
            }
        )
    if not registros:
        raise SystemExit(
            "Nenhuma empresa sem site encontrada no JSON. "
            "A skill aceita somente leads sem site proprio."
        )
    return registros, descartados


def carregar_registros(caminho):
    return _carregar_registros(caminho)[0]


def escrever_csv(registros, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(CSV_HEADERS)
        for registro in registros:
            escritor.writerow(
                [
                    proteger_csv(registro["empresa"]),
                    proteger_csv(registro["whatsapp"]),
                    proteger_csv(registro["localizacao"]),
                    proteger_csv(SEM_SITE),
                    proteger_csv(DIAGNOSTICO_SEM_SITE),
                ]
            )


def _formatador():
    try:
        from csv_formatado import abrir_arquivo, formatar_csv, gerar_xlsx, ler_csv
    except ImportError:
        raise SystemExit("Instale a dependencia: pip install openpyxl")
    return abrir_arquivo, formatar_csv, gerar_xlsx, ler_csv


def comando_csv(args):
    abrir_arquivo, _, gerar_xlsx, _ = _formatador()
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

    registros, descartados = _carregar_registros(args.dados)
    escrever_csv(registros, saida)
    gerar_xlsx(registros, xlsx)
    if not args.nao_abrir:
        abrir_arquivo(xlsx)
    print(
        json.dumps(
            {
                "csv": str(saida),
                "xlsx": str(xlsx),
                "leads": len(registros),
                "sem_site": len(registros),
                "whatsapp_validado": whatsapp_validado(registros),
                "descartados_com_site": descartados,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def comando_formatar(args):
    _, formatar_csv, _, _ = _formatador()
    entrada = Path(args.entrada)
    if not entrada.is_file():
        raise SystemExit("Arquivo nao encontrado: %s" % entrada)
    if entrada.suffix.lower() != ".csv":
        raise SystemExit("A entrada precisa ser um arquivo .csv")
    formatar_csv(entrada, args.saida or None, abrir=not args.nao_abrir)


def comando_csv_adicionar(args):
    abrir_arquivo, _, gerar_xlsx, ler_csv = _formatador()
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
    novos, descartados = _carregar_registros(args.dados)
    chaves_telefone = set()
    for registro in existentes:
        nome = normalizar_chave(registro["empresa"])
        telefone = apenas_digitos(registro["whatsapp"])
        if telefone:
            chaves_telefone.add((nome, telefone))

    adicionadas = 0
    ignoradas = 0
    for registro in novos:
        nome = normalizar_chave(registro["empresa"])
        telefone = apenas_digitos(registro["whatsapp"])
        duplicado = bool(telefone) and (nome, telefone) in chaves_telefone
        if duplicado:
            ignoradas += 1
            continue
        existentes.append(registro)
        if telefone:
            chaves_telefone.add((nome, telefone))
        adicionadas += 1

    escrever_csv(existentes, saida)
    gerar_xlsx(existentes, xlsx)
    if not args.nao_abrir:
        abrir_arquivo(xlsx)
    print(
        json.dumps(
            {
                "csv": str(saida),
                "xlsx": str(xlsx),
                "adicionadas": adicionadas,
                "ignoradas_duplicadas": ignoradas,
                "descartados_com_site": descartados,
                "total_no_csv": len(existentes),
                "sem_site": len(existentes),
                "whatsapp_validado": whatsapp_validado(existentes),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def principal():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Prospeccao de sites: CSV + XLSX colorido")
    sub = parser.add_subparsers(dest="comando", required=True)

    csv_novo = sub.add_parser("csv", help="Cria CSV e XLSX colorido a partir do JSON")
    csv_novo.add_argument("saida")
    csv_novo.add_argument("dados")
    csv_novo.add_argument("--xlsx", default="")
    csv_novo.add_argument("--nao-abrir", action="store_true")
    csv_novo.set_defaults(funcao=comando_csv)

    formatar = sub.add_parser("formatar", help="Formata um CSV existente em XLSX colorido")
    formatar.add_argument("entrada")
    formatar.add_argument("--saida", default="")
    formatar.add_argument("--nao-abrir", action="store_true")
    formatar.set_defaults(funcao=comando_formatar)

    csv_adicionar = sub.add_parser("csv-adicionar", help="Acrescenta leads a uma copia do CSV existente")
    csv_adicionar.add_argument("entrada")
    csv_adicionar.add_argument("dados")
    csv_adicionar.add_argument("--saida", default="")
    csv_adicionar.add_argument("--xlsx", default="")
    csv_adicionar.add_argument("--nao-abrir", action="store_true")
    csv_adicionar.set_defaults(funcao=comando_csv_adicionar)

    args = parser.parse_args()
    args.funcao(args)


if __name__ == "__main__":
    principal()
