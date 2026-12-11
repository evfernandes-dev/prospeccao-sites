# Changelog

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
