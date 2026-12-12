# Auditoria profunda — prospeccao-sites v2.1.1

Data: 10/12/2026
Commit auditado: `98d5f8f`
Tag auditada: `v2.1.1`
Correções F1/F4: `v2.1.2`
Nota externa anterior (v2.1.0): **6,5/10**
Nota provisória desta auditoria: **7,5/10** (8,0 estimado após F1/F4)
Adoção: **2/10**

## Método

- Leitura de `SKILL.md`, README, AUDITORIA, BENCHMARK, SECURITY, CHANGELOG,
  scripts, testes, CI e evals.
- Execução dos 16 testes no commit auditado; 25 após F1/F4.
- Reprodução de cenários com CSV/JSON/XLSX e `unittest.mock`.
- Inspeção de código linha a linha; sem teste de rede real além de
  `example.com`.

## Resumo executivo

Os P0 da auditoria externa da v2.1.0 foram corrigidos na v2.1.1:

- dedupe com telefone/site vazios;
- Resumo contando WhatsApp sem telefone;
- conexão/timeout marcado como fora do ar.

A v2.1.1 tinha **1 inconsistência de dados importante** (CSV vs XLSX para
site social), **1 dedupe ausente no comando `csv`** e **5 lacunas P1** de
segurança/testes/evals. F1 e F4 foram corrigidos na v2.1.2; restam F2, F3,
F5, F6 e F7. O CI está verde em Python 3.9, 3.12 e 3.13.

## Achados

| ID | Sev. | Achado | Arquivo |
| --- | --- | --- | --- |
| F1 | P0 | ~~CSV grava `instagram.com` como site; XLSX grava `Sem site`~~ **Corrigido na v2.1.2** | `planilha.py`, `csv_formatado.py`, `site_utils.py` |
| F2 | P1 | ~~`csv` novo não deduplica; lead repetido entra duas vezes~~ **Corrigido na v2.4.0** (`deduplicar()` usada por `csv` e `csv-adicionar`) | `planilha.py:175` |
| F3 | P1 | `% sem site funcional` ignora “Site sem HTTPS; não responsivo” | `csv_formatado.py:230` |
| F4 | P1 | ~~`check_site` permite localhost/IP privado e redireciona para eles (SSRF)~~ **Corrigido na v2.1.2** | `check_site.py` |
| F5 | P1 | Apóstrofo de proteção (`'=...`) fica visível no CSV | `planilha.py:46` |
| F6 | P1 | Testes não avaliam fórmulas; só comparam texto | `tests/test_smoke.py` |
| F7 | P1 | Não há eval automático de comportamento | `evals/casos.md` |
| F8 | P2 | `csv` não é atômico: se o XLSX falhar, o CSV fica | `planilha.py:175` |
| F9 | P2 | Fórmulas do Resumo usam `Leads!` fixo | `csv_formatado.py:230` |
| F10 | P2 | 404/4xx (fora 401/403/429) não gera diagnóstico | `check_site.py:101` |
| F11 | P2 | `check_site` não executa JS; SPA pode virar “não responsivo” | `check_site.py:40` |
| F12 | P2 | Sem rate limit/backoff por código | `SKILL.md` |
| F13 | P2 | Sem plugin/marketplace e demo | repo |
| F14 | P2 | CI com warnings de Node.js 20 nas actions | `.github/workflows/ci.yml` |
| F15 | P2 | LGPD é política textual; sem ferramenta de remoção/filtro | `SECURITY.md` |
| F16 | P2 | ~~Telefone é texto livre; dedupe só por dígitos~~ **Corrigido na v2.4.0** (`chave_telefone()` ignora o DDI 55; não é E.164 completo) | `planilha.py:217` |

## Detalhes

### F1 — CSV e XLSX discordam sobre site social (P0)

Reprodução: JSON com `site: "https://instagram.com/teste"`. O CSV fica com
`instagram.com`; o XLSX fica com `Sem site`, porque `planilha.extrair_dominio`
não usa a lista `SITES_NAO_PROPRIOS` de `csv_formatado.py:62`.

Impacto: o CSV entregue ao usuário diz que a clínica tem site, quando a regra
da skill diz que Instagram não é site próprio. Isso contamina o lead.

Correção: uma única função de domínio (ou `planilha.extrair_dominio` importando
a lista) usada por CSV e XLSX; se for rede social/agregador, retornar vazio.
Teste: `instagram.com`, `linktr.ee`, `wa.me`, `ifood.com.br`, `doctoralia.com.br`
devem virar `Sem site` nos dois arquivos.

**Status: corrigido na v2.1.2.** A regra de domínio foi para `scripts/site_utils.py`,
usado por `planilha.py` e `csv_formatado.py`. A comparação agora também pega
subdomínios (ex.: `m.facebook.com`). Testes: `TestSitesNaoProprios`.

### F2 — `csv` novo não deduplica (P1)

Reprodução: dois registros idênticos no JSON; `planilha.escrever_csv` gerou 2
linhas. `csv-adicionar` deduplica contra o existente, mas `csv` não.

Impacto: buscas repetidas (ex.: “clínica BH” e “clínica Pina”) duplicam o lead.

Correção: extrair a dedupe de `comando_csv_adicionar` para uma função pura
(`deduplicar(registros, existentes=None)`) e usar em `comando_csv` também.
Chaves só quando telefone/site não vazios. Teste com dois iguais → 1.

### F3 — `% sem site funcional` subconta (P1)

A fórmula é `(B4+B5)/B3`, em que B4 é “Sem site” e B5 é “fora do ar”. Um lead
com `Site sem HTTPS; não responsivo` não entra, embora não tenha site
funcional. O rótulo promete mais do que a fórmula entrega.

Correção: ou renomear para `% sem site ou fora do ar`, ou contar todo
diagnóstico não vazio: `=COUNTIF(Leads!F:F,"?*")/B3`. Teste com um lead
“Site sem HTTPS; não responsivo” → 100% (ou rótulo ajustado).

### F4 — SSRF no `check_site.py` (P1)

`normalizar_url` aceita `http://127.0.0.1:8000`, `http://localhost`,
`http://169.254.169.254` e o `urllib` segue redirects para esses destinos. Um
agente induzido por página maliciosa pode fazer requisições internas.

Correção: resolver o host, bloquear loopback/privado/link-local/reservado e
instalar um `HTTPRedirectHandler` que valide cada salto. Teste sem rede para
`127.0.0.1`, `localhost`, `10.0.0.1`, `169.254.169.254` e redirect para
`127.0.0.1`. Não bloquear domínio público legítimo.

**Status: corrigido na v2.1.2.** `motivo_bloqueio()` valida o host antes da
conexão (IP literal, `localhost`, nome sem ponto e resultado do DNS, incluindo
IPv4-mapeado em IPv6 e faixas não globais como CGNAT). `_RedirectSeguro` valida
cada redirect. Bloqueado retorna `bloqueado: true` e `verificado: false`, nunca
`fora_do_ar`. Limite conhecido: não há pinning de IP, então um DNS que muda
entre a validação e a conexão (DNS rebinding) ainda não é coberto. Testes:
`TestSSRFCheckSite`.

### F5 — Apóstrofo visível (P1)

`proteger_csv("=1+1")` retorna `'=1+1`. No Excel, o apóstrofo pode aparecer
como texto. Foi confirmado na auditoria externa.

Opções:
- prefixar tab (`\t`) em vez de apóstrofo (invisível, mas pode criar recuo);
- manter apóstrofo e documentar como marcador de segurança;
- remover o escape na leitura da própria skill e reaplicar ao gravar (não
  resolve a visualização no CSV).

Escolher uma e testar no Excel/LibreOffice. Não remover a proteção.

### F6 — Fórmulas não são avaliadas nos testes (P1)

Os testes leem `Resumo!B6` e comparam a string da fórmula. Um erro de sintaxe
ou referência quebrada pode passar. A auditoria externa avaliou com LibreOffice;
o CI não.

Correção: job de CI com LibreOffice headless (ou runner que recalcule) que abre
o XLSX, força recálculo e compara `B3..B7` com valores esperados. Alternativa:
usar `formulas`/`pycel`, mas adiciona dependência.

### F7 — Evals automáticos ausentes (P1)

Há 8 casos manuais em `evals/casos.md`, mas nenhum runner. Sem isso, a nota de
comportamento continua baixa.

Correção: runner que chama o agente com cada pedido, coleta o CSV/XLSX e valida
contagem, cores, diagnóstico e resumo. Pode ser um script que use a CLI do
Claude/OpenCode ou uma API; guardar o resultado por caso.

### F8 — `csv` não atômico (P2)

`comando_csv` grava o CSV e depois o XLSX. Se `gerar_xlsx` falhar, sobra um CSV
sem XLSX. Correção: gerar ambos em `.tmp`, validar e só então `os.replace`;
limpar temporários em `finally`.

### F9 — `Leads!` fixo (P2)

`criar_resumo` usa `Leads!B:B` etc. O nome da aba é fixo no código; se alguém
renomear a aba ou reutilizar a função, o Resumo quebra. Correção: usar o nome
real da aba (`ws.title`) em todas as fórmulas; teste com um nome alternativo.

### F10 — 404/4xx sem diagnóstico (P2)

`coletar` retorna `status=404`, `verificado=true`, `diagnostico=""`. O agente
pode ignorar. Correção: mapear 404 para `página não encontrada` e outros 4xx
para `bloqueado`/`não verificado`, sem chamar de fora do ar.

### F11 — Checker estático (P2)

`analisar_html` não executa JS. Um SPA sem meta viewport no HTML inicial vira
“não responsivo”. Já documentado em AUDITORIA; manter e, se possível, usar
Playwright como fallback.

### F12 — Sem rate limit (P2)

O limite de 20 por praça é texto. Não há `sleep`/backoff. Implementar intervalo
entre requisições e parada em 429, ou deixar explícito que o controle é do
agente.

### F13 — Plugin/demo (P2)

Falta manifest de plugin/marketplace e um print/GIF do CSV/XLSX. Isso pesa em
distribuição, não em código.

### F14 — Node 20 nas actions (P2)

O CI mostra warning de depreciação para `actions/checkout@v4` e
`actions/setup-python@v5`. Atualizar para versões compatíveis com Node 24
(quando disponíveis) ou fixar as atuais e documentar.

### F15 — LGPD operacional (P2)

`SECURITY.md` tem política, mas não há ferramenta de remoção/filtro de telefone
de MEI/autônomo. A remoção é manual; documentar no README e criar um comando
`remover` por empresa/telefone, se necessário.

### F16 — Telefone livre (P2)

O campo é texto livre; a dedupe usa só dígitos. Isso é suficiente para o fluxo
atual, mas não normaliza E.164. Se for usar em CRM, criar campo normalizado.

## O que está bom

- P0 da auditoria externa corrigidos e cobertos por testes.
- CSV injection cobre `=`, `@`, `+`, `-`, tab e quebra de linha.
- Incremento grava em cópia e impede sobrescrever a entrada.
- Leitura tolerante de CSV (título, delimitador, aliases).
- `check_site` distingue 5xx, 403/429, SSL e timeout.
- 25 testes após F1/F4; CI 3.9/3.12/3.13 verde.
- SECURITY/LGPD, CHANGELOG, evals manuais e benchmark com fonte.
- Auditoria externa e limites documentados com honestidade.

## Plano recomendado (para o Claude)

### P0

1. F1: unificar `extrair_dominio` e bloquear redes sociais nos dois formatos.
2. F2: deduplicar no `csv` novo.
3. F3: corrigir o rótulo/fórmula de `% sem site funcional`.
4. F4: bloquear IP privado/loopback e redirects no `check_site`.

### P1

5. F5: decidir o escape do CSV e testar no Excel/LibreOffice.
6. F6: recálculo real das fórmulas no CI.
7. F7: runner de evals com 5–8 casos.

### P2

8. F8–F16 conforme tempo.

## Critérios de aceite

- Nenhum P0/P1 aberto.
- Testes novos para F1–F7.
- CI verde em 3.9, 3.12 e 3.13.
- Fórmulas avaliadas, não só comparadas como texto.
- `csv` e XLSX com o mesmo site/“Sem site”.
- SSRF bloqueado sem quebrar sites públicos.
- Release v2.2.0 com changelog.

## Nota

- Externa v2.1.0: **6,5/10**.
- Provisória v2.1.1: **7,5/10**.
- Se F1–F7 forem corrigidos e testados, a expectativa é **8,3–8,5/10**,
  pendente de nova auditoria externa.
