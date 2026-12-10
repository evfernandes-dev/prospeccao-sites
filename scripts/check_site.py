#!/usr/bin/env python3
"""Checa disponibilidade, HTTPS e viewport de um site e devolve JSON.

Uso:
    python check_site.py https://exemplo.com.br

Regras:
- Status 5xx: Site fora do ar.
- Certificado SSL invalido: Certificado SSL invalido.
- Erro de conexao, DNS ou timeout: nao verificado (nao marque fora do ar).
- URL final sem https: Site sem HTTPS.
- Sem meta viewport: nao responsivo.
- 401/403/429: bloqueado (nao trate como fora do ar).
"""

import argparse
import json
import re
import ssl
import sys
import urllib.error
import urllib.request


USER_AGENT = (
    "Mozilla/5.0 (compatible; prospeccao-sites/2.1; "
    "+https://github.com/evfernandes-dev/prospeccao-sites)"
)
LIMITE_BYTES = 200_000


def normalizar_url(url):
    texto = (url or "").strip()
    if not texto:
        raise SystemExit("Informe uma URL.")
    if not re.match(r"^https?://", texto, re.IGNORECASE):
        texto = "https://" + texto
    return texto


def analisar_html(html):
    viewport = bool(
        re.search(r"<meta[^>]+name\s*=\s*[\"']viewport[\"']", html or "", re.IGNORECASE)
    )
    return {"viewport": viewport}


def criar_contexto():
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def diagnosticar(
    status=None,
    https=True,
    viewport=None,
    erro="",
    bloqueado=False,
    certificado_invalido=False,
):
    if erro or (status is not None and status >= 500):
        return "Site fora do ar"
    if certificado_invalido:
        return "Certificado SSL inválido"
    problemas = []
    if not https:
        problemas.append("Site sem HTTPS")
    if viewport is False:
        problemas.append("não responsivo")
    return "; ".join(problemas[:2])


def coletar(url, timeout=15):
    url = normalizar_url(url)
    requisicao = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    contexto = criar_contexto()
    try:
        with urllib.request.urlopen(requisicao, timeout=timeout, context=contexto) as resposta:
            final_url = resposta.geturl()
            status = getattr(resposta, "status", 200)
            charset = resposta.headers.get_content_charset() or "utf-8"
            html = resposta.read(LIMITE_BYTES).decode(charset, errors="replace")
        https = final_url.lower().startswith("https://")
        viewport = analisar_html(html)["viewport"]
        bloqueado = status in (401, 403, 429)
        return {
            "url": url,
            "final_url": final_url,
            "status": status,
            "https": https,
            "viewport": viewport,
            "fora_do_ar": False,
            "verificado": True,
            "bloqueado": bloqueado,
            "certificado_invalido": False,
            "erro": "",
            "diagnostico": diagnosticar(status, https, viewport, "", bloqueado),
        }
    except urllib.error.HTTPError as exc:
        final_url = getattr(exc, "url", None) or getattr(exc, "filename", None) or url
        https = final_url.lower().startswith("https://")
        bloqueado = exc.code in (401, 403, 429)
        erro = "" if exc.code < 500 else str(exc)
        return {
            "url": url,
            "final_url": final_url,
            "status": exc.code,
            "https": https,
            "viewport": None,
            "fora_do_ar": exc.code >= 500,
            "verificado": True,
            "bloqueado": bloqueado,
            "certificado_invalido": False,
            "erro": erro,
            "diagnostico": diagnosticar(exc.code, https, None, erro, bloqueado),
        }
    except urllib.error.URLError as exc:
        motivo = getattr(exc, "reason", exc)
        if isinstance(motivo, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(exc):
            return {
                "url": url,
                "final_url": url,
                "status": None,
                "https": True,
                "viewport": None,
                "fora_do_ar": False,
                "verificado": True,
                "bloqueado": False,
                "certificado_invalido": True,
                "erro": str(exc),
                "diagnostico": "Certificado SSL inválido",
            }
        return {
            "url": url,
            "final_url": url,
            "status": None,
            "https": url.lower().startswith("https://"),
            "viewport": None,
            "fora_do_ar": False,
            "verificado": False,
            "bloqueado": False,
            "certificado_invalido": False,
            "erro": str(exc),
            "diagnostico": "",
        }
    except (TimeoutError, OSError) as exc:
        return {
            "url": url,
            "final_url": url,
            "status": None,
            "https": url.lower().startswith("https://"),
            "viewport": None,
            "fora_do_ar": False,
            "verificado": False,
            "bloqueado": False,
            "certificado_invalido": False,
            "erro": str(exc),
            "diagnostico": "",
        }


def principal():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Checa site para prospeccao")
    parser.add_argument("url")
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args()
    print(json.dumps(coletar(args.url, args.timeout), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    principal()
