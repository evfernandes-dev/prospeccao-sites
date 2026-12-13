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
        "doctoranytime.com.br",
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
        "keepo.io",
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
        "netlify.app",
    },
}

ROTULOS = {
    "sem_presenca": "Sem site",
    "a_confirmar": "A confirmar",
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
    "a_confirmar": "frio",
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


def _hosts(texto):
    """Pares (host, confiavel) achados no texto, na ordem, sem "www.".

    `confiavel` diz se o host pode virar um domínio próprio por conta própria:
    com "https://"/"www." na frente, ou com TLD conhecido. Sem isso, uma frase
    como "Instagram padaria.oficial" inventaria um domínio e descartaria um
    lead válido. A trava não vale para domínio de família conhecida, que é
    reconhecido pelo nome e não precisa de aval do TLD.
    """
    for achado in PADRAO_HOST.finditer(texto):
        host = re.sub(r"^www\.", "", achado.group("host").lower().rstrip("."))
        confiavel = bool(achado.group("prefixo")) or achado.group("tld").lower() in TLDS_CONHECIDOS
        yield host, confiavel


def _familia(dominio):
    """Nome da família do domínio, ou None quando é domínio próprio."""
    for categoria, dominios in FAMILIAS.items():
        for alvo in dominios:
            if dominio == alvo or dominio.endswith("." + alvo):
                return categoria
    return None


def _presenca(categoria, dominio):
    return Presenca(
        categoria=categoria,
        dominio=dominio,
        rotulo=ROTULOS[categoria],
        oportunidade=OPORTUNIDADES[categoria],
    )


def presenca_por_categoria(categoria, dominio=""):
    """Presenca montada a partir de uma categoria ja conhecida (lida de um CSV)."""
    if categoria not in ROTULOS:
        categoria = "sem_presenca"
    return _presenca(categoria, dominio)


def classificar_presenca(site):
    """Classifica o campo Site em uma das famílias de presença digital.

    Um domínio próprio em qualquer posição do texto ganha de tudo: é o sinal
    mais forte. Sem domínio próprio, vale a primeira família reconhecida.
    """
    texto = limpar(site)
    if not texto or normalizar_chave(texto) in VALORES_SEM_SITE:
        return _presenca("sem_presenca", "")
    familias = []
    for dominio, confiavel in _hosts(texto):
        categoria = _familia(dominio)
        if categoria is None:
            if confiavel:
                return _presenca("site_proprio", dominio)
            continue
        familias.append((categoria, dominio))
    if not familias:
        return _presenca("sem_presenca", "")
    categoria, dominio = familias[0]
    return _presenca(categoria, dominio)


def confirmacao_sem_site_valida(confirmacao):
    """True só quando o texto relata verificação no Maps E na busca web.

    "Sem site" é afirmação negativa: sem esse relato o lead não pode sair como
    sem_presenca. O texto vem do agente, que deve citar as duas fontes (de
    preferência com data e URL), por exemplo: "Maps 12/12/2026: ficha sem campo
    Site; busca web 12/12/2026: sem domínio próprio".
    """
    chave = normalizar_chave(confirmacao)
    if not chave:
        return False
    tem_maps = "maps" in chave
    tem_busca = any(palavra in chave for palavra in ("busca", "pesquisa", "search"))
    return tem_maps and tem_busca


def classificar_lead(site, confirmacao=""):
    """Classifica o lead aplicando a trava de verificação do "Sem site".

    Site vazio sem relato de verificação no Maps+busca não vira sem_presenca:
    vira `a_confirmar` (frio). A trava é de código, não de instrução, para que
    nenhuma execução consiga carimbar "Sem site" sem confirmação.
    """
    presenca = classificar_presenca(site)
    if presenca.categoria == "sem_presenca" and not confirmacao_sem_site_valida(
        confirmacao
    ):
        return _presenca("a_confirmar", "")
    return presenca


def oportunidade_do_lead(presenca, diagnostico=""):
    """Oportunidade da categoria, esquentada quando o site próprio tem defeito.

    Site próprio fora do ar, sem HTTPS, não responsivo ou com SSL inválido é
    lead de refação, não lead frio. O diagnóstico vem do check_site.py.
    """
    if presenca.categoria == "site_proprio" and limpar(diagnostico):
        return "morno"
    return presenca.oportunidade


def detalhe_do_lead(presenca, diagnostico=""):
    """O que explica a categoria: o defeito do site, ou o domínio achado."""
    diagnostico = limpar(diagnostico)
    if presenca.categoria == "site_proprio" and diagnostico:
        return diagnostico
    if presenca.dominio:
        return presenca.dominio
    if presenca.categoria == "a_confirmar" and not diagnostico:
        return "não confirmado"
    return diagnostico


def extrair_dominio(site):
    """Domínio próprio do negócio, ou "" quando ele não tem um.

    Construtor grátis conta como domínio para esta função: há uma página, ainda
    que em subdomínio de terceiro.
    """
    presenca = classificar_presenca(site)
    if presenca.categoria in CATEGORIAS_SEM_SITE:
        return ""
    return presenca.dominio


def tem_site_proprio(site):
    return bool(extrair_dominio(site))


def normalizar_status_whatsapp(valor):
    chave = normalizar_chave(valor)
    if chave in STATUS_WHATSAPP:
        return "whatsapp"
    if chave in STATUS_NAO_WHATSAPP:
        return "nao_whatsapp"
    return "nao_verificado"


def evidencia_whatsapp_valida(evidencia):
    """True só quando a evidência cita um link de WhatsApp ou diz "WhatsApp".

    Texto livre qualquer ("achei no Instagram") não pinta a célula de verde:
    sem API configurada, a cor verde é a única prova que o usuário tem.
    """
    texto = limpar(evidencia).lower()
    if not texto:
        return False
    if NEGACAO_WHATSAPP.search(texto):
        return False
    if any(link in texto for link in LINKS_WHATSAPP):
        return True
    return "whatsapp" in normalizar_chave(texto).replace(" ", "")


def whatsapp_confirmado(whatsapp, status="", evidencia=""):
    if not limpar(whatsapp):
        return False
    status = normalizar_status_whatsapp(status)
    if status == "whatsapp":
        return True
    if status == "nao_whatsapp":
        return False
    return evidencia_whatsapp_valida(evidencia)


def proteger_csv(valor):
    """Neutraliza fórmula no começo da célula, mantendo telefone com "+"."""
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
