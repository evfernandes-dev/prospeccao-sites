#!/usr/bin/env python3
"""Valida se um telefone esta no WhatsApp usando uma API configurada.

Uso:
    python check_whatsapp.py "+55 81 91234-5678"
    python check_whatsapp.py 5581912345678 --url "https://api.exemplo.com/check?phone={phone}"
    python check_whatsapp.py 5581912345678 --url "https://api.exemplo.com/check" --token SEU_TOKEN

Variaveis de ambiente:
    WHATSAPP_CHECK_API_URL     URL com {phone} ou endpoint que aceita ?phone=
    WHATSAPP_CHECK_API_TOKEN   Token Bearer opcional
    WHATSAPP_CHECK_API_KEY     Header apikey opcional
    WHATSAPP_CHECK_API_METHOD  GET (padrao) ou POST
    WHATSAPP_CHECK_API_FIELD   Campo booleano da resposta (opcional)

Sem API configurada, retorna whatsapp=null e status nao_verificado. O script
nao abre wa.me, nao faz login e nao burla CAPTCHA. A cor verde no XLSX so deve
ser usada quando whatsapp=true (ou quando houver evidencia publica).
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

CAMPOS_BOOL = {
    "whatsapp",
    "exists",
    "numberexists",
    "isexist",
    "isvalid",
    "valid",
    "iswhatsapp",
    "registered",
    "haswhatsapp",
    "onwhatsapp",
}


def apenas_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def montar_url(base, telefone):
    base = (base or "").strip()
    if not base:
        return ""
    if "{phone}" in base or "{telefone}" in base:
        return (
            base.replace("{phone}", telefone)
            .replace("{telefone}", telefone)
        )
    separador = "&" if "?" in base else "?"
    return base + separador + urllib.parse.urlencode({"phone": telefone})


def _chave(texto):
    return re.sub(r"[^a-z0-9]", "", str(texto or "").lower())


def _converter_bool(valor):
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)) and valor in (0, 1):
        return bool(valor)
    if isinstance(valor, str):
        texto = _chave(valor)
        if texto in {"true", "sim", "1", "yes", "valid", "valido", "whatsapp"}:
            return True
        if texto in {
            "false",
            "nao",
            "no",
            "0",
            "invalid",
            "invalido",
            "notfound",
            "naoexiste",
        }:
            return False
    return None


def interpretar_resposta(dados, campo=""):
    alvo = _chave(campo) if campo else ""

    def procurar(objeto):
        if isinstance(objeto, dict):
            for chave, valor in objeto.items():
                chave_normalizada = _chave(chave)
                if alvo and chave_normalizada == alvo:
                    convertido = _converter_bool(valor)
                    if convertido is not None:
                        return convertido
                if not alvo and chave_normalizada in CAMPOS_BOOL:
                    convertido = _converter_bool(valor)
                    if convertido is not None:
                        return convertido
            for valor in objeto.values():
                if isinstance(valor, (dict, list)):
                    encontrado = procurar(valor)
                    if encontrado is not None:
                        return encontrado
        elif isinstance(objeto, list):
            for item in objeto:
                encontrado = procurar(item)
                if encontrado is not None:
                    return encontrado
        return None

    return procurar(dados)


def verificar(
    telefone,
    url="",
    token="",
    chave_api="",
    metodo="GET",
    campo="",
    timeout=20,
):
    digitos = apenas_digitos(telefone)
    resultado = {
        "telefone": telefone,
        "whatsapp": None,
        "verificado": False,
        "status": "nao_verificado",
        "fonte": "nao_configurado",
        "erro": "",
    }
    if len(digitos) < 10:
        resultado["erro"] = "Telefone invalido: informe DDD e numero."
        resultado["fonte"] = "erro"
        return resultado

    url = montar_url(url, digitos)
    if not url:
        resultado["erro"] = (
            "Configure WHATSAPP_CHECK_API_URL ou use --url com uma API de "
            "verificacao de WhatsApp."
        )
        return resultado

    esquema = urllib.parse.urlsplit(url).scheme.lower()
    if esquema not in {"http", "https"}:
        resultado["erro"] = "A URL da API precisa usar http ou https."
        resultado["fonte"] = "erro"
        return resultado

    metodo = (metodo or "GET").upper()
    dados = None
    cabecalhos = {
        "Accept": "application/json",
        "User-Agent": "prospeccao-sites/2.3",
    }
    if token:
        cabecalhos["Authorization"] = "Bearer " + token
    if chave_api:
        cabecalhos["apikey"] = chave_api
    if metodo == "POST":
        dados = json.dumps({"phone": digitos}).encode("utf-8")
        cabecalhos["Content-Type"] = "application/json"

    requisicao = urllib.request.Request(
        url, data=dados, headers=cabecalhos, method=metodo
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=timeout) as resposta:
            corpo = resposta.read(1024 * 1024).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        resultado["fonte"] = "erro"
        resultado["erro"] = "API respondeu HTTP %s." % exc.code
        return resultado
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        resultado["fonte"] = "erro"
        resultado["erro"] = "Falha ao consultar a API: %s" % exc
        return resultado

    try:
        payload = json.loads(corpo)
    except ValueError:
        resultado["fonte"] = "erro"
        resultado["erro"] = "A API nao retornou JSON valido."
        return resultado

    encontrado = interpretar_resposta(payload, campo)
    if encontrado is None:
        resultado["fonte"] = "erro"
        resultado["erro"] = "Resposta sem campo booleano de WhatsApp reconhecido."
        return resultado

    resultado["whatsapp"] = encontrado
    resultado["verificado"] = True
    resultado["status"] = "whatsapp" if encontrado else "nao_whatsapp"
    resultado["fonte"] = "api"
    return resultado


def principal():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Verifica se um telefone esta no WhatsApp via API configurada"
    )
    parser.add_argument("telefone")
    parser.add_argument("--url", default=os.environ.get("WHATSAPP_CHECK_API_URL", ""))
    parser.add_argument(
        "--token", default=os.environ.get("WHATSAPP_CHECK_API_TOKEN", "")
    )
    parser.add_argument(
        "--api-key", default=os.environ.get("WHATSAPP_CHECK_API_KEY", "")
    )
    parser.add_argument(
        "--method", default=os.environ.get("WHATSAPP_CHECK_API_METHOD", "GET")
    )
    parser.add_argument(
        "--field", default=os.environ.get("WHATSAPP_CHECK_API_FIELD", "")
    )
    parser.add_argument("--timeout", type=int, default=20)
    args = parser.parse_args()

    resultado = verificar(
        args.telefone,
        url=args.url,
        token=args.token,
        chave_api=args.api_key,
        metodo=args.method,
        campo=args.field,
        timeout=args.timeout,
    )
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    if resultado["fonte"] == "erro" and resultado["whatsapp"] is None:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(principal())
