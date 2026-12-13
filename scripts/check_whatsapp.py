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
import time
import urllib.error
import urllib.parse
import urllib.request

from site_utils import evidencia_whatsapp_valida

GREEN_API_URL = "https://api.green-api.com/waInstance{instance}/checkWhatsapp/{token}"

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


def com_codigo_pais_br(digitos):
    """Garante o DDI 55 na frente de um numero BR (DDD + 8/9 digitos).

    A API de validacao so reconhece o numero com codigo do pais. Sem isso ela
    responde not_found mesmo para numeros com WhatsApp real.
    """
    if not digitos:
        return digitos
    if digitos.startswith("55") and len(digitos) in (12, 13):
        return digitos
    if len(digitos) in (10, 11):
        return "55" + digitos
    return digitos


def numeros_br_candidatos(texto):
    """Extrai cada numero de telefone de um campo com varios juntos.

    O campo 'telefone' as vezes guarda mais de um numero separado por '/' ou
    ','  (ex.: duas linhas do mesmo negocio). Concatenar tudo em uma sequencia
    de digitos so gera numero invalido; aqui cada numero e tratado a parte.
    """
    partes = re.split(r"[/,;]| ou ", texto or "")
    candidatos = []
    for parte in partes:
        digitos = apenas_digitos(parte)
        if len(digitos) >= 10:
            candidatos.append(digitos)
    return candidatos or ([apenas_digitos(texto)] if apenas_digitos(texto) else [])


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


def montar_url_green(instance_id, token):
    """Endpoint do Green API (checkWhatsapp). O telefone vai no corpo."""
    instance_id = (instance_id or "").strip()
    token = (token or "").strip()
    if not instance_id or not token:
        return ""
    return GREEN_API_URL.format(instance=instance_id, token=token)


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
    metodo="",
    campo="",
    timeout=20,
    evidencia="",
    green_instance="",
    green_token="",
):
    url = url or os.environ.get("WHATSAPP_CHECK_API_URL", "")
    token = token or os.environ.get("WHATSAPP_CHECK_API_TOKEN", "")
    chave_api = chave_api or os.environ.get("WHATSAPP_CHECK_API_KEY", "")
    campo = campo or os.environ.get("WHATSAPP_CHECK_API_FIELD", "")
    green_instance = green_instance or os.environ.get("GREEN_API_INSTANCE_ID", "")
    green_token = green_token or os.environ.get("GREEN_API_TOKEN", "")
    metodo = (metodo or os.environ.get("WHATSAPP_CHECK_API_METHOD", "GET")).upper()
    digitos = com_codigo_pais_br(apenas_digitos(telefone))
    resultado = {
        "telefone": telefone,
        "whatsapp_conta": None,
        "whatsapp_nome": None,
        "whatsapp_nome_fonte": None,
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

    verde = False
    url = (url or "").strip()
    if not url and green_instance and green_token:
        url = montar_url_green(green_instance, green_token)
        verde = True
    if not url:
        if evidencia_whatsapp_valida(evidencia):
            resultado.update(
                whatsapp=True,
                verificado=True,
                status="whatsapp",
                fonte="evidencia",
            )
            return resultado
        resultado["erro"] = (
            "Sem API de verificacao. Configure WHATSAPP_CHECK_API_URL, "
            "GREEN_API_INSTANCE_ID + GREEN_API_TOKEN, ou informe --evidencia "
            "com link/texto publico de WhatsApp."
        )
        return resultado

    esquema = urllib.parse.urlsplit(url).scheme.lower()
    if esquema not in {"http", "https"}:
        resultado["erro"] = "A URL da API precisa usar http ou https."
        resultado["fonte"] = "erro"
        return resultado

    if verde:
        metodo = "POST"
    cabecalhos = {
        "Accept": "application/json",
        "User-Agent": "prospeccao-sites/2.3",
    }
    if token:
        cabecalhos["Authorization"] = "Bearer " + token
    if chave_api:
        cabecalhos["apikey"] = chave_api

    tentativas_restantes = 2  # 1a tentativa + 1 retry com a variante do 9o digito
    tentativas_429 = 4
    numero_tentado = digitos
    while True:
        dados = None
        if metodo == "POST":
            campo_telefone = "phoneNumber" if verde else "phone"
            dados = json.dumps({campo_telefone: numero_tentado}).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
            url_tentativa = url
        else:
            url_tentativa = montar_url(url, numero_tentado)

        requisicao = urllib.request.Request(
            url_tentativa, data=dados, headers=cabecalhos, method=metodo
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=timeout) as resposta:
                corpo = resposta.read(1024 * 1024).decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and tentativas_429 > 0:
                # Rate limit: espera e tenta de novo, nao gasta a tentativa
                # reservada para a variante do 9o digito.
                tentativas_429 -= 1
                espera = float(exc.headers.get("Retry-After", 2)) if exc.headers else 2
                time.sleep(max(espera, 1))
                continue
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

        # API propria (validador-parabola): numero com 9 digitos pode nao
        # bater com a conta registrada sem o 9 (ou vice-versa). A API devolve
        # a variante certa em "account"; tenta ela antes de desistir.
        if (
            isinstance(payload, dict)
            and payload.get("status") == "account_mismatch"
            and payload.get("matchType") in (None, "ninth_digit")
            and payload.get("account")
            and tentativas_restantes > 1
        ):
            variante = apenas_digitos(str(payload["account"]))
            curto, longo = sorted((numero_tentado, variante), key=len)
            if (
                re.fullmatch(r"55[0-9]{2}[6-9][0-9]{7}", curto)
                and longo == curto[:4] + "9" + curto[4:]
            ):
                numero_tentado = variante
                tentativas_restantes -= 1
                continue

        encontrado = interpretar_resposta(payload, campo)
        if encontrado is None:
            resultado["fonte"] = "erro"
            resultado["erro"] = (
                "Resposta sem campo booleano de WhatsApp reconhecido."
            )
            return resultado

        if (
            encontrado is True
            and not verde
            and isinstance(payload, dict)
            and payload.get("status") == "found"
            and payload.get("exists") is True
            and payload.get("number") == payload.get("account") == numero_tentado
        ):
            resultado["whatsapp_conta"] = numero_tentado
            nome = payload.get("name")
            origem = payload.get("nameSource")
            if (
                isinstance(nome, str)
                and nome.strip()
                and origem in ("verifiedName", "businessName", "pushName")
            ):
                resultado["whatsapp_nome"] = nome.strip()
                resultado["whatsapp_nome_fonte"] = origem

        resultado["whatsapp"] = encontrado
        resultado["verificado"] = True
        resultado["status"] = "whatsapp" if encontrado else "nao_whatsapp"
        resultado["fonte"] = "green_api" if verde else "api"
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
    parser.add_argument(
        "--evidencia",
        default="",
        help="Link/texto publico que prova o WhatsApp (usado sem API)",
    )
    parser.add_argument(
        "--green-instance", default=os.environ.get("GREEN_API_INSTANCE_ID", "")
    )
    parser.add_argument("--green-token", default=os.environ.get("GREEN_API_TOKEN", ""))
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
        evidencia=args.evidencia,
        green_instance=args.green_instance,
        green_token=args.green_token,
    )
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    if resultado["fonte"] == "erro" and resultado["whatsapp"] is None:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(principal())
