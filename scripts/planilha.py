#!/usr/bin/env python3
"""Gera e atualiza CSV de prospeccao com presenca digital classificada e XLSX colorido.

Uso:
    python planilha.py csv saida.csv dados.json [--xlsx saida.xlsx] [--somente-sem-site] [--nao-abrir]
    python planilha.py formatar entrada.csv [--saida saida.xlsx] [--somente-sem-site] [--nao-abrir]
    python planilha.py csv-adicionar entrada.csv dados.json [--saida copia.csv] [--xlsx copia.xlsx] [--somente-sem-site] [--nao-abrir]

Regras:
- Cada lead e classificado pela presenca digital: sem site, so rede social, so
  agregador, so link na bio, so WhatsApp, so perfil Google, site em construtor
  gratis ou site proprio.
- A Oportunidade sai da categoria: quente (nao tem site proprio), morno (pagina
  fraca ou site proprio com defeito) e frio (site proprio saudavel).
- `--somente-sem-site` mantem apenas as categorias quentes, que e o
  comportamento das versoes 2.2 a 2.4.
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
    CATEGORIAS_SEM_SITE,
    ROTULO_OPORTUNIDADE,
    ROTULOS,
    classificar_lead,
    detalhe_do_lead,
    normalizar_status_whatsapp,
    oportunidade_do_lead,
    proteger_csv,
    whatsapp_confirmado,
)
from check_whatsapp import verificar as verificar_whatsapp
from check_whatsapp import com_codigo_pais_br, numeros_br_candidatos

CSV_HEADERS = [
    "Empresa",
    "WhatsApp",
    "Localização",
    "Presença",
    "Detalhe",
    "Oportunidade",
]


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
    """Mesma proteção aplicada no CSV. Chamar duas vezes não muda o resultado."""
    return proteger_csv(valor)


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


def rotulo_presenca(registro):
    categoria = registro.get("presenca") or "sem_presenca"
    return registro.get("rotulo") or ROTULOS.get(categoria, ROTULOS["sem_presenca"])


def rotulo_oportunidade(registro):
    return ROTULO_OPORTUNIDADE.get(registro.get("oportunidade"), "Quente")


def contar_oportunidades(registros):
    """Quantos leads em cada nivel, para o resumo dizer algo de verdade."""
    contagem = {nivel: 0 for nivel in ROTULO_OPORTUNIDADE}
    for registro in registros:
        nivel = registro.get("oportunidade")
        if nivel in contagem:
            contagem[nivel] += 1
    return contagem


def contar_presencas(registros):
    contagem = {}
    for registro in registros:
        categoria = registro.get("presenca") or "sem_presenca"
        contagem[categoria] = contagem.get(categoria, 0) + 1
    return contagem




def chave_telefone(valor):
    """Só os dígitos, sem o DDI 55, para "81 9..." e "+55 81 9..." baterem.

    O DDI só é removido quando o que sobra tem tamanho de telefone com DDD
    (10 ou 11 dígitos), para não cortar o DDD 55 de um número local.
    """
    digitos = apenas_digitos(valor)
    if digitos.startswith("55") and len(digitos) in (12, 13):
        return digitos[2:]
    return digitos


def chave_lead(registro):
    """Chave de duplicidade: nome + telefone, ou nome + local sem telefone.

    Sem telefone o lead ficava fora da dedupe. Usar o local no lugar do
    telefone evita a linha repetida sem juntar duas lojas de mesmo nome em
    cidades diferentes.
    """
    nome = normalizar_chave(registro.get("empresa"))
    telefone = chave_telefone(registro.get("whatsapp"))
    if telefone:
        return nome, telefone
    return nome, normalizar_chave(registro.get("localizacao"))


def deduplicar(novos, existentes=None):
    """Junta `novos` em `existentes` ignorando repetidos. Devolve a lista e as contagens."""
    lista = list(existentes or [])
    vistos = {chave_lead(registro) for registro in lista}
    adicionadas = 0
    ignoradas = 0
    for registro in novos:
        chave = chave_lead(registro)
        if chave in vistos:
            ignoradas += 1
            continue
        vistos.add(chave)
        lista.append(registro)
        adicionadas += 1
    return lista, adicionadas, ignoradas


def copia_disponivel(saida):
    if not saida.exists():
        return saida
    contador = 2
    while True:
        alternativa = saida.with_name("%s (%d)%s" % (saida.stem, contador, saida.suffix))
        if not alternativa.exists():
            return alternativa
        contador += 1


def montar_registro(normalizado):
    """Transforma os campos crus em um lead classificado."""
    presenca = classificar_lead(
        normalizado.get("site"), normalizado.get("confirmacao")
    )
    diagnostico = limpar(normalizado.get("diagnostico"))
    detalhe = detalhe_do_lead(presenca, diagnostico)
    if not detalhe and presenca.categoria == "sem_presenca":
        detalhe = limpar(normalizado.get("confirmacao"))
    nome = "".join(c for c in limpar(normalizado.get("whatsapp_nome")) if c.isprintable())
    conta = limpar(normalizado.get("whatsapp_conta"))
    telefone = limpar(normalizado.get("whatsapp"))
    if nome and conta and conta != com_codigo_pais_br(apenas_digitos(telefone)):
        nome = f"{nome} (+{conta})"
    return {
        "whatsapp_nome": texto_seguro(nome),
        "empresa": texto_seguro(normalizado.get("empresa")),
        "whatsapp": texto_seguro(normalizado.get("whatsapp")),
        "whatsapp_status": normalizar_status_whatsapp(
            normalizado.get("whatsapp_status")
        ),
        "whatsapp_evidencia": limpar(normalizado.get("whatsapp_evidencia")),
        "localizacao": texto_seguro(normalizado.get("localizacao")),
        "site": presenca.dominio,
        "presenca": presenca.categoria,
        "rotulo": presenca.rotulo,
        "detalhe": texto_seguro(detalhe),
        "oportunidade": oportunidade_do_lead(presenca, diagnostico),
        "diagnostico": diagnostico,
    }


def _carregar_registros(caminho, somente_sem_site=False):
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
        "whatsapp_nome",
        "whatsapp_conta",
        "whatsapp_status",
        "whatsapp_evidencia",
        "site",
        "diagnostico",
        "localizacao",
        "confirmacao",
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
            elif chave in {"whatsapp nome", "whatsapp conta"}:
                chave = chave.replace(" ", "_")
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
            elif chave in {
                "confirmacao",
                "confirmacao site",
                "confirmacao da ausencia de site",
                "verificacao",
                "verificacao site",
                "prova sem site",
            }:
                chave = "confirmacao"
            if chave in campos:
                normalizado[chave] = limpar(valor)
        if not limpar(normalizado.get("empresa")):
            continue
        registro = montar_registro(normalizado)
        if somente_sem_site and registro["presenca"] not in CATEGORIAS_SEM_SITE:
            descartados += 1
            continue
        registros.append(registro)
    if not registros:
        raise SystemExit(
            "Nenhuma empresa aproveitavel no JSON. Confira o campo empresa"
            + (" e o filtro --somente-sem-site." if somente_sem_site else ".")
        )
    return registros, descartados


def carregar_registros(caminho, somente_sem_site=False):
    return _carregar_registros(caminho, somente_sem_site)[0]


def escrever_csv(registros, caminho):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        incluir_nome = any(r.get("whatsapp_nome") for r in registros)
        escritor.writerow(CSV_HEADERS + (["Nome WhatsApp"] if incluir_nome else []))
        for registro in registros:
            escritor.writerow(
                [
                    proteger_csv(registro["empresa"]),
                    proteger_csv(registro["whatsapp"]),
                    proteger_csv(registro["localizacao"]),
                    proteger_csv(rotulo_presenca(registro)),
                    proteger_csv(registro.get("detalhe")),
                    proteger_csv(rotulo_oportunidade(registro)),
                    *([proteger_csv(registro.get("whatsapp_nome"))] if incluir_nome else []),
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

    brutos, descartados = _carregar_registros(args.dados, args.somente_sem_site)
    registros, _, ignoradas = deduplicar(brutos)
    escrever_csv(registros, saida)
    gerar_xlsx(registros, xlsx)
    if not args.nao_abrir:
        abrir_arquivo(xlsx)
    contagem = contar_oportunidades(registros)
    print(
        json.dumps(
            {
                "csv": str(saida),
                "xlsx": str(xlsx),
                "leads": len(registros),
                "quentes": contagem["quente"],
                "mornos": contagem["morno"],
                "frios": contagem["frio"],
                "presencas": contar_presencas(registros),
                "whatsapp_validado": whatsapp_validado(registros),
                "ignoradas_duplicadas": ignoradas,
                "descartados_pelo_filtro": descartados,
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
    formatar_csv(
        entrada,
        args.saida or None,
        abrir=not args.nao_abrir,
        somente_sem_site=args.somente_sem_site,
    )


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

    existentes = ler_csv(entrada, somente_sem_site=args.somente_sem_site)
    novos, descartados = _carregar_registros(args.dados, args.somente_sem_site)
    existentes, adicionadas, ignoradas = deduplicar(novos, existentes)

    escrever_csv(existentes, saida)
    gerar_xlsx(existentes, xlsx)
    if not args.nao_abrir:
        abrir_arquivo(xlsx)
    contagem = contar_oportunidades(existentes)
    print(
        json.dumps(
            {
                "csv": str(saida),
                "xlsx": str(xlsx),
                "adicionadas": adicionadas,
                "ignoradas_duplicadas": ignoradas,
                "descartados_pelo_filtro": descartados,
                "total_no_csv": len(existentes),
                "quentes": contagem["quente"],
                "mornos": contagem["morno"],
                "frios": contagem["frio"],
                "presencas": contar_presencas(existentes),
                "whatsapp_validado": whatsapp_validado(existentes),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def comando_validar_whatsapp(args):
    entrada = Path(args.dados)
    if not entrada.is_file():
        raise SystemExit("Arquivo de dados nao encontrado: %s" % entrada)
    with entrada.open("r", encoding="utf-8-sig") as arquivo:
        dados = json.load(arquivo)
    if not isinstance(dados, list) or not dados:
        raise SystemExit("O JSON deve ser uma lista com pelo menos uma empresa.")

    if args.saida:
        saida = Path(args.saida)
        if saida.resolve() == entrada.resolve():
            raise SystemExit("A saida nao pode ser o proprio arquivo de entrada.")
        if saida.exists():
            raise SystemExit("O arquivo %s ja existe. Escolha outro nome." % saida)
    else:
        saida = copia_disponivel(
            entrada.with_name("%s - validado%s" % (entrada.stem, entrada.suffix))
        )
        if saida.suffix.lower() != ".json":
            saida = saida.with_suffix(".json")

    contagem = {
        "whatsapp": 0,
        "nao_whatsapp": 0,
        "nao_verificado": 0,
        "sem_telefone": 0,
    }
    fontes = {}
    for item in dados:
        if not isinstance(item, dict):
            continue
        campos_perfil = ("whatsapp_conta", "whatsapp_nome", "whatsapp_nome_fonte")
        for campo in campos_perfil:
            item[campo] = None
        telefone = (
            item.get("whatsapp")
            or item.get("telefone")
            or item.get("celular")
            or ""
        )
        if not limpar(telefone):
            item["whatsapp_status"] = (
                normalizar_status_whatsapp(item.get("whatsapp_status"))
                if item.get("whatsapp_status")
                else "nao_verificado"
            )
            contagem["sem_telefone"] += 1
            continue
        evidencia = (
            item.get("whatsapp_evidencia") or item.get("evidencia") or ""
        )
        # Um campo telefone pode trazer mais de um numero (ex. "(81) 1111 /
        # (81) 2222"). Concatenar tudo gera lixo; testa cada numero a parte e
        # fica com o primeiro que confirmar WhatsApp.
        candidatos = numeros_br_candidatos(telefone) or [telefone]
        resultado = None
        for candidato in candidatos:
            resultado = verificar_whatsapp(candidato, evidencia=evidencia)
            if resultado["whatsapp"] is True:
                break
        if resultado["whatsapp"] is True:
            for campo in campos_perfil:
                item[campo] = resultado.get(campo)
            item["whatsapp_status"] = "whatsapp"
            contagem["whatsapp"] += 1
        elif resultado["whatsapp"] is False:
            item["whatsapp_status"] = "nao_whatsapp"
            contagem["nao_whatsapp"] += 1
        else:
            atual = normalizar_status_whatsapp(item.get("whatsapp_status"))
            item["whatsapp_status"] = atual
            contagem["nao_verificado"] += 1
        fontes[resultado["fonte"]] = fontes.get(resultado["fonte"], 0) + 1

    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "json": str(saida),
                "leads": len([item for item in dados if isinstance(item, dict)]),
                "whatsapp": contagem["whatsapp"],
                "nao_whatsapp": contagem["nao_whatsapp"],
                "nao_verificado": contagem["nao_verificado"],
                "sem_telefone": contagem["sem_telefone"],
                "por_fonte": fontes,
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

    def comum(sub_parser):
        sub_parser.add_argument(
            "--somente-sem-site",
            action="store_true",
            help="Mantem apenas as categorias quentes (sem site proprio)",
        )
        sub_parser.add_argument("--nao-abrir", action="store_true")
        return sub_parser

    csv_novo = comum(sub.add_parser("csv", help="Cria CSV e XLSX colorido a partir do JSON"))
    csv_novo.add_argument("saida")
    csv_novo.add_argument("dados")
    csv_novo.add_argument("--xlsx", default="")
    csv_novo.set_defaults(funcao=comando_csv)

    formatar = comum(sub.add_parser("formatar", help="Formata um CSV existente em XLSX colorido"))
    formatar.add_argument("entrada")
    formatar.add_argument("--saida", default="")
    formatar.set_defaults(funcao=comando_formatar)

    csv_adicionar = comum(
        sub.add_parser("csv-adicionar", help="Acrescenta leads a uma copia do CSV existente")
    )
    csv_adicionar.add_argument("entrada")
    csv_adicionar.add_argument("dados")
    csv_adicionar.add_argument("--saida", default="")
    csv_adicionar.add_argument("--xlsx", default="")
    csv_adicionar.set_defaults(funcao=comando_csv_adicionar)

    validar = sub.add_parser(
        "validar-whatsapp",
        help="Preenche whatsapp_status de um JSON (API, Green API ou evidencia)",
    )
    validar.add_argument("dados")
    validar.add_argument("--saida", default="")
    validar.set_defaults(funcao=comando_validar_whatsapp)

    args = parser.parse_args()
    args.funcao(args)


if __name__ == "__main__":
    principal()
