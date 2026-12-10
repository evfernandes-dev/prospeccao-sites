---
name: prospeccao-sites
description: Prospecta empresas de qualquer segmento (clínica, padaria, academia, restaurante, salão etc.) em uma cidade, estado, vários estados ou no Brasil inteiro e gera/atualiza uma planilha XLSX com Empresa, WhatsApp validado por evidência pública, domínio do site clicável e diagnóstico. Use quando o usuário pedir para "prospectar empresas", "encontrar padarias/acadêmicas/clínicas em ...", "gerar planilha de leads", "prospecção de sites", "adicionar empresas à planilha" ou "leads sem site".
license: MIT
compatibility: Claude Code, OpenCode e outros clientes de Agent Skills. Requer Python 3.9+, openpyxl e uma ferramenta de pesquisa (web search, web fetch ou navegador).
metadata:
  version: 1.0.0
  author: evfernandes-dev
---

# Prospecção de Sites

Prospecta empresas de qualquer segmento e entrega uma planilha pronta para
vender sites: nome, WhatsApp, site e diagnóstico. Responda no idioma do usuário.

## Regras

- Só dados públicos de empresas. Nunca invente nome, telefone, site ou evidência.
- Nunca envie mensagem, ligue, faça login nem burle CAPTCHA ou bloqueio.
- WhatsApp só fica verde com evidência pública (ver abaixo). Sem evidência, fica sem cor.
- Nunca altere a planilha do usuário: o modo incremento grava em uma cópia.
- Sem pesquisa disponível, pare e diga o que habilitar.

## Fluxo

### 1. Entender o pedido

Extraia: **segmento** (padaria, clínica, academia...), **escopo** (cidade,
estado, vários estados ou Brasil inteiro) e **quantidade**. Só pergunte o que
estiver faltando.

- Sem quantidade: use 20 por praça.
- Brasil inteiro: pesquise **estado a estado**, de 20 em 20 por estado.
- Vários estados: um estado por vez, respeitando o limite por estado.

### 2. Pesquisar

Para cada praça, rode buscas variadas e abra as páginas reais:

- `{segmento} {cidade}`, `{segmento} {bairro} {cidade}`, `{segmento} {estado}`
- `"endereço" {segmento} {cidade}`, `{segmento} contato WhatsApp {cidade}`

Confirme que a empresa fica na localidade pelo endereço publicado. Prefira o
site próprio do negócio. Não aceite apenas o trecho da busca: abra a página.

Campos por empresa:

- **empresa**: nome do negócio.
- **whatsapp**: telefone/WhatsApp publicado (com DDD).
- **whatsapp_evidencia**: link `wa.me` / `api.whatsapp.com` ou trecho da fonte
  dizendo que o número é WhatsApp (ex.: botão de WhatsApp no perfil).
- **site**: site próprio (URL completa ou domínio). Sem site, deixe vazio.
- **diagnostico**: motivo curto (regra abaixo).

### 3. Diagnosticar

Abra o site quando existir e escreva no máximo 2 problemas por linha:

- Não abre: `Site fora do ar`
- Sem `https://`: `Site sem HTTPS`
- Sem meta viewport: `não responsivo`
- Combine separando por `; `: `Site sem HTTPS; não responsivo`
- Sem site: `Sem site` (o script preenche sozinho)

### 4. Montar o JSON

Crie `prospeccao-tmp/dados.json`:

```json
[
  {
    "empresa": "Padaria Exemplo",
    "whatsapp": "+55 81 91234-5678",
    "whatsapp_evidencia": "https://wa.me/5581912345678 no site oficial",
    "site": "https://www.padariaexemplo.com.br/menu",
    "diagnostico": "Site sem HTTPS; não responsivo"
  },
  {
    "empresa": "Mercado Sem Site",
    "whatsapp": "+55 81 3232-1010",
    "whatsapp_evidencia": "",
    "site": "",
    "diagnostico": ""
  }
]
```

O script mostra só o domínio (`padariaexemplo.com.br`) na planilha. Campos
aceitos: `empresa` (ou `nome`), `whatsapp` (ou `telefone`), `site`,
`whatsapp_evidencia` (ou `evidencia`), `diagnostico` (ou `motivo`).

### 5. Gerar a planilha

Planilha nova:

```bash
python "<skill_dir>/scripts/planilha.py" criar "prospeccao_padarias_pe.xlsx" prospeccao-tmp/dados.json
```

Incremento em planilha existente (grava sempre em cópia):

```bash
python "<skill_dir>/scripts/planilha.py" adicionar "planilha.xlsx" prospeccao-tmp/dados.json
```

O padrão é `planilha - atualizada.xlsx`; use `--saida nome.xlsx` para escolher.
Duplicadas (mesma empresa + telefone ou site) são ignoradas automaticamente.

### 6. Conferir e responder

- Abra a saída com openpyxl e confirme: cabeçalho, links azuis, verde só nas
  linhas com evidência e fórmulas na aba Resumo.
- Responda com: caminho do arquivo, total de leads, quantos sem site, quantos
  com WhatsApp validado e fontes bloqueadas.
- Lembre que a planilha é um retrato da data e que a evidência de WhatsApp é
  pública, não confirmação oficial.

## A planilha

Aba `Leads`, quatro colunas:

| Coluna | Conteúdo |
| --- | --- |
| Empresa | Nome do negócio |
| WhatsApp | Número; fundo verde só com evidência pública |
| Site | Só o domínio, azul e clicável; `Sem site` quando não tem |
| Diagnóstico | Motivo curto, ex.: `Site sem HTTPS; não responsivo` |

Aba `Resumo` com fórmulas: total de leads, leads sem site, leads com site e %
sem site.

## Limite do WhatsApp

Não é possível confirmar de forma definitiva se um número é WhatsApp. A skill
marca como validado apenas com evidência pública (`wa.me`, `api.whatsapp.com`,
botão de WhatsApp no perfil ou texto explícito da fonte). Confirmação total
exigiria acesso oficial à API do WhatsApp, o que está fora do escopo.

## Personalizar

Para exibir o segmento no lugar de "Empresa" (ex.: "Padaria"), troque
`HEADERS[0]` e os rótulos em `scripts/planilha.py` (`Empresa` → segmento).
Nada mais muda.
