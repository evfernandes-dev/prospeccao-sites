# Changelog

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
