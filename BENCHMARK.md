# Benchmark: prospeccao-sites vs skills populares

Data: 10/12/2026. Estrelas mudam; os números são um retrato do dia.

## Repositórios analisados

| Repositório | Estrelas | Escopo | O que se destaca |
| --- | ---: | --- | --- |
| obra/superpowers | 335.962 | Framework/metodologia | Testes, scripts, docs, release, plugins para vários agentes |
| anthropics/skills | 206.709 | Skills oficiais | Especificação, template e skills de referência |
| addyosmani/agent-skills | 123.980 | Engenharia | CI, references, scripts, evals, CONTRIBUTING |
| cloudflare/security-audit-skill | 84.169 | Auditoria de segurança | Foco em segurança, bench, findings legíveis por máquina |
| coreyhaines31/marketingskills | 65.629 | Marketing | CI, testes, scripts, evals, validação de skills |
| wshobson/agents | 43.425 | Agentes/skills multi-ferramenta | Validação, evals, scorecards, geradores |
| vercel-labs/skills | 43.116 | Ferramenta de skills | CLI, schema, testes, e2e, changesets |
| **prospeccao-sites** | **0** | **Prospecção de empresas** | **CSV + XLSX colorido, Google Maps, auditoria** |

## O que os melhores têm em comum

- `SKILL.md` com frontmatter claro e descrição objetiva.
- README de instalação e uso.
- Scripts e/ou references para tirar detalhe do `SKILL.md`.
- Testes e CI.
- Evals ou critérios de avaliação.
- Segurança explícita (dados, segredos, dependências, conteúdo não confiável).
- Versionamento, changelog e release.
- Compatibilidade com mais de um agente.
- Exemplos e casos de uso.

## Onde a prospeccao-sites está

| Critério | Situação |
| --- | --- |
| `SKILL.md` padrão | Sim |
| README básico | Sim |
| CSV + XLSX com cores | Sim |
| Abre no Excel | Sim |
| CSV novo/existente/incremento | Sim |
| Google Maps opcional | Sim |
| References | Sim (`references/google-maps.md`) |
| Scripts | Sim (`planilha.py`, `csv_formatado.py`, `check_site.py`) |
| Testes | Sim (`tests/`) |
| CI | Sim (GitHub Actions, Python 3.9 e 3.12) |
| Segurança documentada | Sim (`SECURITY.md`, `AUDITORIA.md`) |
| Proteção contra fórmula no CSV | Sim |
| Proteção contra prompt injection | Regra explícita; não é sandbox técnico |
| Changelog | Sim |
| Exemplo de entrada | Sim (`examples/`) |
| Evals de skill | Não |
| Plugin/marketplace | Não |
| Release/tag | A criar nesta versão |
| Tópicos no GitHub | A criar nesta versão |
| Adoção/comunidade | Inicial (0 estrelas) |

## Nota

A nota abaixo é de qualidade e segurança para o nicho, não de popularidade.

| Dimensão | Nota | Comentário |
| --- | ---: | --- |
| Funcionalidade | 9,0 | Cobre CSV novo, existente e incremento; Google Maps; diagnóstico |
| Segurança | 8,5 | CSV, fórmula, prompt injection, sem segredos; falta sandbox de navegador |
| Documentação | 9,0 | README, SKILL, auditoria, segurança, changelog, exemplo |
| Testes | 7,5 | Testes de fumaça + CI; faltam evals de comportamento |
| Compatibilidade | 8,0 | Claude Code/OpenCode/MCP; falta manifest de plugin |
| Manutenção | 8,5 | Scripts limpos, versão, changelog; release recém-criada |
| Comunidade | 1,0 | Repositório novo, sem estrelas ou issues |
| **Qualidade/segurança** | **8,4/10** | **Boa para uso real no nicho** |
| **Adoção** | **2,0/10** | **Precisa de distribuição e prova social** |

Antes da auditoria a nota de qualidade era cerca de 7,0. Depois das correções,
testes e documentação, ficou em cerca de 8,4.

## O que falta para ser completa

1. **Evals de skill** — casos com pedido real, saída esperada, contagem de
   leads, cores e diagnóstico. Os melhores repositórios medem comportamento,
   não só código.
2. **Manifest de plugin/marketplace** — facilitar instalação em um comando no
   Claude Code e em marketplaces de skills.
3. **Release e tópicos** — tag `v2.1.0`, release no GitHub e topics
   (`agent-skills`, `claude-code`, `opencode`, `prospecting`, `leads`, `csv`,
   `xlsx`).
4. **Demo** — um GIF ou print do CSV e do XLSX colorido aumenta a confiança.
5. **Verificação de CNPJ/situação cadastral** — hoje a skill confia no que a
   fonte pública mostra.
6. **Rate limiting e lote** — limites explícitos para Google Maps e sites
   evitam bloqueios e uso abusivo.
7. **Sandbox de navegador** — a regra contra prompt injection é textual; um
   sandbox/allowlist reduziria o risco técnico.
8. **Internacionalização** — a skill é em português; uma versão em inglês
   ampliaria a adoção.

## Riscos que continuam

- WhatsApp: evidência pública não é confirmação oficial.
- Google Maps: layout e bloqueios mudam; não há API paga.
- Sites: 403/429 são “bloqueado”, não “fora do ar”.
- Dados públicos podem estar desatualizados.
- CSV não tem cor; a cor fica no XLSX.

## Conclusão

A prospeccao-sites está acima da média em documentação, segurança e cuidado
com o arquivo do usuário. Para o nicho, é uma skill completa e utilizável. Para
competir com as mais usadas, faltam evals, distribuição (plugin/tópicos) e
prova social.
