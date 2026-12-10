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

VALORES_SEM_SITE = {"sem site", "nao tem site", "-"}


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
