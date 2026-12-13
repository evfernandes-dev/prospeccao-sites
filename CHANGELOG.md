# Changelog

## 2.5.3

**Documenta o backend configurado para validação de WhatsApp.**

- `SKILL.md` ganha a seção "Backend configurado: validador-parabola" com
  passo a passo de deploy, pareamento por QR, secret `VALIDATOR_KEY` e as
  três env vars (`WHATSAPP_CHECK_API_URL`, `_METHOD`, `_TOKEN`).

## 2.5.2

**Validação de WhatsApp simples e automática em lote.**

- Novo comando `planilha.py validar-whatsapp dados.json`: aplica a cascata
  API genérica → Green API → evidência pública, preenche `whatsapp_status` de
  todos os leads e grava em cópia (`dados - validado.json`), com resumo por
  fonte.
- `check_whatsapp.py` aceita `--evidencia` (link/texto público de WhatsApp) e
  `--green-instance`/`--green-token`; com `GREEN_API_INSTANCE_ID` +
  `GREEN_API_TOKEN` chama o `checkWhatsapp` do Green API direto, sem n8n nem
  adaptador, e devolve `fonte: green_api`.
- `verificar()` passa a ler as variáveis de ambiente sozinho e mantém o status
  anterior quando não há fonte nova.
- SKILL.md e README atualizados com o fluxo em lote.
- 4 testes novos (79 no total).

## 2.5.1

**Trava automática de verificação do "Sem site".** A regra de ouro vira código:
`site` vazio só vira `sem_presenca` quando o lead traz o novo campo
`confirmacao` relatando verificação no Maps **e** na busca web.

- Nova categoria `a_confirmar` ("A confirmar", frio). `classificar_lead()` em
  `site_utils.py` rebaixa para ela qualquer lead com `site` vazio sem
  `confirmacao` válida (`confirmacao_sem_site_valida()` exige as duas fontes).
- `planilha.py` aceita os campos `confirmacao` / `verificacao` e grava a prova
  no Detalhe do lead `Sem site`, para o roundtrip do CSV funcionar.
- `csv_formatado.py` aplica a mesma trava ao ler CSV: linha "Sem site" sem
  prova Maps+busca no Detalhe vira `A confirmar`. CSV das versões antigas passa
  pelo mesmo crivo.
- `a_confirmar` fica fora do `--somente-sem-site` até ser verificado.
- XLSX: aba Resumo passa a rotular frios como "site próprio ou a confirmar" e a
  nota explica a trava.
- SKILL.md e README atualizados (nove categorias, campo `confirmacao`).
- 4 testes novos (75 no total).

## 2.5.0

**Mudança de regra: a skill deixa de filtrar e passa a classificar.** Em vez de
aceitar só negócio sem site, ela classifica a presença digital de cada lead em
oito categorias e atribui uma oportunidade. O comportamento das versões 2.2 a
2.4 continua disponível em `--somente-sem-site`.

Por que: "não tem site" é uma afirmação negativa que nenhuma fonte prova, e o
script só a carimbava. Classificar o que foi encontrado é afirmação positiva,
derivável do domínio por código.

- Nova função `classificar_presenca()` em `scripts/site_utils.py` com as
  categorias `sem_presenca`, `rede_social`, `agregador`, `link_na_bio`,
  `contato_whatsapp`, `perfil_google`, `construtor_gratis` e `site_proprio`.
  `FAMILIAS`, `ROTULOS` e `OPORTUNIDADES` concentram a taxonomia; agregador
  novo entra com uma linha.
- Oportunidade por lead: `quente` (não tem site próprio), `morno` (página em
  construtor grátis, ou site próprio com defeito) e `frio` (site próprio
  saudável).
- CSV e XLSX passam de 5 para 6 colunas: Empresa, WhatsApp, Localização,
  Presença, Detalhe e Oportunidade. As colunas constantes `Site` (`SEM SITE`) e
  `Diagnóstico` (`Sem site`) deixam de existir.
- **`check_site.py` volta ao caminho principal.** O diagnóstico de site (fora do
  ar, sem HTTPS, não responsivo, SSL inválido) esquenta o lead de frio para
  morno e aparece na coluna Detalhe. Desde a v2.2.0 o script era código morto.
- Resumo deixa de ser tautológico. Antes, `% sem site` era 100% por construção;
  agora o Resumo traz quentes, mornos, frios, % quentes e a contagem por
  categoria de presença.
- Cores por nível no XLSX: vermelho `C00000` quente, âmbar `ED7D31` morno,
  cinza `A6A6A6` frio. Verde do WhatsApp inalterado.
- `--somente-sem-site` nos três comandos (`csv`, `formatar`, `csv-adicionar`) e
  em `csv_formatado.py`, mantendo apenas as categorias quentes.
- CSV das versões antigas continua sendo lido: a categoria é derivada da coluna
  Site, e `Diagnóstico` com valor `Sem site` é ignorado como diagnóstico.
- `negocio.site` e `sites.google.com` passam a contar como `perfil_google`, não
  como site próprio. Antes descartavam o lead; agora ele fica quente.
- A trava de TLD da v2.4.0 deixa de valer para domínio de família conhecida, que
  é reconhecido pelo nome. Corrige `linktr.ee` e `bit.ly`, que caíam em
  `sem_presenca` por terem TLD fora de `TLDS_CONHECIDOS`.
- Testes passam de 56 para 71, com `TestTaxonomiaDePresenca` e
  `TestSaidaClassificada`, incluindo um teste que falha se qualquer coluna da
  saída voltar a ser constante.

## 2.4.0

Correções da auditoria da v2.3.0.

- `extrair_dominio` varre o texto inteiro em vez de olhar só o começo. Um campo
  como `www.exemplo.com.br (fora do ar)` passava como "sem site" e entrava na
  planilha; agora descarta o lead. E-mail (`contato@exemplo.com.br`) e perfil
  (`@padaria.oficial`) continuam não contando como site.
- Domínio solto no meio de uma frase só vale quando o TLD está em
  `TLDS_CONHECIDOS`, para a frase "Instagram padaria.oficial" não descartar um
  lead válido. Com `https://` ou `www.`, qualquer TLD vale.
- Agregadores de cardápio, delivery e agenda entraram em `SITES_NAO_PROPRIOS`:
  `goomer.app`, `anota.ai`, `aiqfome.com`, `rappi.com.br`, `99food.com.br`,
  `cardapioweb.com`, `menudino.com`, `abrahao.com.br`, `booksy.com`,
  `zenklub.com.br`, `bio.link`, `lnk.bio`, `beacons.ai`, `g.page`, `goo.gl` e
  `whatsapp.com`. Eles deixam de descartar o lead.
- Evidência de WhatsApp agora precisa citar um link (`wa.me`,
  `api.whatsapp.com`, `chat.whatsapp.com`, `wa.link`, `w.app`) ou a palavra
  WhatsApp. Texto livre como "achei no Instagram" não pinta mais a célula de
  verde, e negação ("não tem whatsapp") nunca conta como evidência.
- `proteger_csv` saiu de `planilha.py` para `site_utils.py` e passou a valer
  também no XLSX. Antes o CSV gravava `'@SUM(1+1)` e o XLSX gravava
  `@SUM(1+1)`; os dois arquivos agora mostram o mesmo texto. A função é
  idempotente.
- O comando `csv` passa a deduplicar (F2 da auditoria profunda). A dedupe virou
  a função pura `deduplicar()`, usada por `csv` e `csv-adicionar`, e o comando
  `csv` reporta `ignoradas_duplicadas`.
- Lead sem telefone entra na dedupe pela dupla nome + localização; antes ficava
  de fora. Mesmo nome em praça diferente continua sendo dois leads.
- Telefone é comparado sem o DDI 55 (F16). `+55 81 99999-0000` e
  `81 99999-0000` viram o mesmo lead, e o DDD 55 de um número local não é
  cortado.
- Testes passam de 36 para 56.

## 2.3.0

- Adiciona validação real de WhatsApp via API configurável em
  `WHATSAPP_CHECK_API_URL` (`scripts/check_whatsapp.py`), com suporte a token e
  chave de API.
- Novo campo `whatsapp_status`: `whatsapp`, `nao_whatsapp` ou
  `nao_verificado`.
- XLSX fica verde só quando a validação confirma WhatsApp ou há evidência
  pública; `nao_whatsapp` e `nao_verificado` ficam sem cor.
- Evidência antiga não pinta de verde quando a validação diz que o número não
  está no WhatsApp.
- `wa.me` não é tratado como validação automática: ele abre para qualquer
  número. Sem API/evidência, o status fica `nao_verificado`.
- README e SKILL documentam a configuração da API e a limitação.
- Testes passam de 28 para 36.

## 2.2.0

- **Mudança de regra:** a skill agora prospecta somente negócios **sem site
  próprio**. Leads com site (mesmo ruim ou fora do ar) são descartados.
- Google Maps/Playwright passa a ser a verificação prioritária do campo Site;
  sem navegador, busca web/fetch confirmam a ausência de domínio próprio.
- CSV e XLSX passam a ter 5 colunas: Empresa, WhatsApp, Localização, Site e
  Diagnóstico. A coluna Evidência foi removida da saída.
- Site sai sempre como `SEM SITE` e Diagnóstico como `Sem site`, em vermelho
  forte no XLSX.
- WhatsApp continua verde apenas com evidência pública; a evidência fica
  interna e serve só para validação/cor.
- Resumo atualizado: total, leads sem site, WhatsApp validado e % sem site.
- Scripts descartam automaticamente registros/linhas com site próprio.
- README, SKILL, referência do Google Maps, exemplos e evals atualizados.
- Testes passam de 25 para 28.

## 2.1.2

- Corrige CSV e XLSX divergirem para redes sociais: a regra de domínio agora
  fica em `scripts/site_utils.py` e é usada pelos dois formatos. Instagram,
  linktr.ee, wa.me, ifood.com.br e doctoralia.com.br viram `Sem site` nos dois.
- `check_site.py`: bloqueia localhost, IP privado, loopback, link-local,
  reservado, CGNAT, multicast e localhost, inclusive em redirects. Esses casos
  viram `bloqueado` e `não verificado`, nunca `fora do ar`.
- Testes novos para F1 e F4, sem rede real (DNS e conexão mockados); a suíte
  passa de 16 para 25 testes.
- Lista de redes/agregadores ampliada (Facebook, Telegram, X/Twitter,
  Pinterest, Threads).

## 2.1.1

- Corrige dedupe que tratava telefone/site vazios como chave e descartava leads
  distintos.
- Corrige o Resumo para contar WhatsApp só com telefone e evidência.
- `check_site.py`: conexão/DNS/timeout vira `não verificado`; só 5xx é fora do ar.
- Corrige a codificação do `AUDITORIA.md`.
- Adiciona testes de dedupe, CLI, helper de abertura, 4 leads, fórmula do Resumo
  e timeout/500 do `check_site` (16 testes).
- Adiciona `evals/casos.md`, seção de LGPD e fonte/data no benchmark.

## 2.1.0

- Adiciona testes de fumaça e CI para Python 3.9 e 3.12.
- Adiciona `scripts/check_site.py` para checar status, HTTPS, certificado e viewport.
- Adiciona `certifi` para validar certificados SSL no Windows.
- Reforça a proteção contra injeção de fórmula no CSV.
- Adiciona regra contra prompt injection em conteúdo da web.
- Adiciona `SECURITY.md`, `CHANGELOG.md`, `BENCHMARK.md` e exemplo de JSON.
- Atualiza README, SKILL, auditoria e metadados do repositório.

## 2.0.0

- Auditoria completa da skill.
- Abre o XLSX no Excel automaticamente, com `--nao-abrir` para headless.
- Corrige injeção de fórmula no CSV.
- Corrige leitura de CSV com linha de título e separador alternativo.
- Corrige altura das linhas para textos longos.
- Corrige o campo `whatsapp_evidencia` do JSON.
- Remove os comandos legados `criar` e `adicionar`.
- README reescrito, básico e resumido.
- Cria `AUDITORIA.md`.

## 1.2.0

- Adiciona Google Maps opcional via Playwright MCP.
- Adiciona `references/google-maps.md`.

## 1.1.0

- Adiciona geração de CSV + XLSX colorido.
- Adiciona comandos `csv`, `formatar` e `csv-adicionar`.

## 1.0.0

- Versão inicial da skill.
