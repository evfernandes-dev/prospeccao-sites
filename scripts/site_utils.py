#!/usr/bin/env python3
"""Classificação da presença digital, compartilhada por planilha.py e csv_formatado.py.

Um único lugar decide o que o negócio tem na porta de entrada — nada, rede
social, agregador, link na bio, WhatsApp, perfil do Google, construtor grátis
ou site próprio — para o CSV e o XLSX mostrarem sempre a mesma coisa.

A classificação é determinística: sai do domínio, não de julgamento. Só a
categoria `sem_presenca` é uma afirmação negativa e depende de confirmação
externa (Google Maps e busca web), por isso é a única que o agente pode errar
sem o código perceber.
"""

import re
import unicodedata
from collections import namedtuple


# Famílias de presença digital. Nenhum domínio daqui é site próprio: o negócio
# não é dono dele e não leva o conteúdo embora se quiser sair.
FAMILIAS = {
    "rede_social": {
        "instagram.com",
        "facebook.com",
        "fb.me",
        "m.me",
        "twitter.com",
        "x.com",
        "pinterest.com",
        "threads.net",
        "tiktok.com",
        "youtube.com",
        "linkedin.com",
        "t.me",
    },
    "agregador": {
        "ifood.com.br",
        "doctoralia.com.br",
        "rappi.com.br",
        "99food.com.br",
        "aiqfome.com",
        "goomer.app",
        "goomer.com.br",
        "anota.ai",
        "cardapioweb.com",
        "menudino.com",
        "abrahao.com.br",
        "booksy.com",
        "zenklub.com.br",
    },
    "link_na_bio": {
        "linktr.ee",
        "linkr.bio",
        "bio.link",
        "lnk.bio",
        "beacons.ai",
        "contate.me",
        "bit.ly",
    },
    "contato_whatsapp": {
        "wa.me",
        "wa.link",
        "w.app",
        "whatsapp.com",
        "api.whatsapp.com",
        "chat.whatsapp.com",
    },
    "perfil_google": {
        "g.page",
        "goo.gl",
        "negocio.site",
        "sites.google.com",
    },
    # Tem página, mas em subdomínio de terceiro: o negócio não é dono do
    # endereço. Vale como site fraco, não como ausência de site.
    "construtor_gratis": {
        "wixsite.com",
        "webnode.page",
        "webnode.com.br",
        "blogspot.com",
        "wordpress.com",
        "weebly.com",
        "lojaintegrada.com.br",
        "mercadoshops.com.br",
        "catalogo.nuvemshop.com.br",
    },
}

ROTULOS = {
    "sem_presenca": "Sem site",
    "rede_social": "Só rede social",
    "agregador": "Só agregador",
    "link_na_bio": "Só link na bio",
    "contato_whatsapp": "Só WhatsApp",
    "perfil_google": "Só perfil Google",
    "construtor_gratis": "Site em construtor grátis",
    "site_proprio": "Site próprio",
}

# Quente = não tem site próprio, dá para vender um. Morno = tem página fraca ou
# com defeito, dá para vender refação. Frio = site próprio saudável.
OPORTUNIDADES = {
    "sem_presenca": "quente",
    "rede_social": "quente",
    "agregador": "quente",
    "link_na_bio": "quente",
    "contato_whatsapp": "quente",
    "perfil_google": "quente",
    "construtor_gratis": "morno",
    "site_proprio": "frio",
}

ROTULO_OPORTUNIDADE = {"quente": "Quente", "morno": "Morno", "frio": "Frio"}

# As categorias que o filtro `--somente-sem-site` mantém.
CATEGORIAS_SEM_SITE = frozenset(
    categoria for categoria, nivel in OPORTUNIDADES.items() if nivel == "quente"
)

# Compatibilidade: a lista plana de domínios que não são site próprio.
SITES_NAO_PROPRIOS = frozenset(
    dominio
    for categoria, dominios in FAMILIAS.items()
    if categoria != "construtor_gratis"
    for dominio in dominios
)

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

# Último rótulo aceito quando o domínio aparece solto no meio de um texto, sem
# "https://" nem "www.". Sem essa trava, uma frase como "Instagram
# padaria.oficial" viraria um domínio próprio e descartaria um lead válido.
TLDS_CONHECIDOS = {
    "br", "com", "net", "org", "info", "site", "online", "store", "shop",
    "app", "dev", "me", "io", "co", "biz", "tv", "cc", "us", "pt", "es",
    "ar", "link", "bio", "ai", "page", "gl", "life", "club", "digital",
    "agency", "studio", "design", "tech", "blog", "email", "fit", "fun",
    "pro", "services", "solutions", "vip", "world", "xyz",
}

# O domínio pode vir cercado de texto ("exemplo.com.br (fora do ar)") porque o
# campo chega de busca e de CSV editado à mão. O lookbehind com "@" impede que
# o domínio de um e-mail seja lido como site.
PADRAO_HOST = re.compile(
    r"(?<![@\w.-])(?P<prefixo>https?://|www\.)?"
    r"(?P<host>(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?P<tld>[a-z]{2,}))"
    r"(?![\w-])",
    re.IGNORECASE,
)

# Links que provam que o número atende no WhatsApp.
LINKS_WHATSAPP = (
    "wa.me/",
    "api.whatsapp.com",
    "chat.whatsapp.com",
    "wa.link/",
    "w.app/",
)

# "não tem whatsapp" não é evidência de WhatsApp.
NEGACAO_WHATSAPP = re.compile(
    r"n[ãa]o\s+(?:tem|possui|e|é|usa|atende\s+(?:por|no))\s+whats",
    re.IGNORECASE,
)

Presenca = namedtuple("Presenca", "categoria dominio rotulo oportunidade")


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
