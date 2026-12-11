#!/usr/bin/env python3
"""Regras compartilhadas de site entre planilha.py e csv_formatado.py.

Um único lugar decide o que conta como site próprio, para o CSV e o XLSX
mostrarem sempre a mesma coisa.
"""

import re
import unicodedata


# Domínios de redes sociais, links de WhatsApp e marketplaces: não são site próprio.
SITES_NAO_PROPRIOS = {
    "instagram.com",
    "facebook.com",
    "fb.me",
    "m.me",
    "linktr.ee",
    "linkr.bio",
    "wa.me",
    "wa.link",
    "w.app",
    "api.whatsapp.com",
    "contate.me",
    "bit.ly",
    "t.me",
    "twitter.com",
    "x.com",
    "pinterest.com",
    "threads.net",
    "ifood.com.br",
    "doctoralia.com.br",
    "tiktok.com",
    "youtube.com",
    "linkedin.com",
}

VALORES_SEM_SITE = {"sem site", "nao tem site", "-", "sem site proprio", "nao possui site"}
SEM_SITE = "SEM SITE"
DIAGNOSTICO_SEM_SITE = "Sem site"

STATUS_WHATSAPP = {"whatsapp", "sim", "validado", "verificado", "true", "1"}
STATUS_NAO_WHATSAPP = {
    "nao whatsapp",
    "invalido",
    "invalid",
    "false",
    "0",
    "nao",
    "nao e whatsapp",
    "nao possui whatsapp",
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


def extrair_dominio(site):
    texto = limpar(site)
    if not texto or normalizar_chave(texto) in VALORES_SEM_SITE:
        return ""
    texto = re.sub(r"^[a-z]+://", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"^www\.", "", texto, flags=re.IGNORECASE)
    texto = re.split(r"[/?#]", texto, maxsplit=1)[0].strip().rstrip(".")
    if "." not in texto or " " in texto:
        return ""
    texto = texto.lower()
    for dominio in SITES_NAO_PROPRIOS:
        if texto == dominio or texto.endswith("." + dominio):
            return ""
    return texto


def tem_site_proprio(site):
    return bool(extrair_dominio(site))


def normalizar_status_whatsapp(valor):
    chave = normalizar_chave(valor)
    if chave in STATUS_WHATSAPP:
        return "whatsapp"
    if chave in STATUS_NAO_WHATSAPP:
        return "nao_whatsapp"
    return "nao_verificado"


def whatsapp_confirmado(whatsapp, status="", evidencia=""):
    if not limpar(whatsapp):
        return False
    status = normalizar_status_whatsapp(status)
    if status == "whatsapp":
        return True
    if status == "nao_whatsapp":
        return False
    return bool(limpar(evidencia))
