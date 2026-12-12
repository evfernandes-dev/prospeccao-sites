# Benchmark: prospeccao-sites vs skills populares

Data: 10/12/2026. Estrelas coletadas com `gh search repos --sort stars` na
data; números mudam. Comparar um repo novo de nicho com frameworks de
centenas de milhares de estrelas mede adoção, não qualidade.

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
| Abre no app padrão (Excel) | Sim |
| CSV novo/existente/incremento | Sim |
| Google Maps opcional | Sim |
| References | Sim (`references/google-maps.md`) |
| Scripts | Sim (`planilha.py`, `csv_formatado.py`, `check_site.py`) |
| Testes | Sim (`tests/`) |
| CI | Sim (GitHub Actions, Python 3.9, 3.12 e 3.13) |
| Segurança documentada | Sim (`SECURITY.md`, `AUDITORIA.md`) |
| Proteção contra fórmula no CSV | Sim |
| Proteção contra prompt injection | Regra explícita; não é sandbox técnico |
| Changelog | Sim |
| Exemplo de entrada | Sim (`examples/`) |
| Evals de skill | Manual (8 casos em `evals/`) |
| Plugin/marketplace | Não |
| Release/tag | Sim (v2.1.2) |
| Tópicos no GitHub | Sim |
| Adoção/comunidade | Inicial (0 estrelas) |

## Nota

A nota abaixo é de qualidade e segurança para o nicho, não de popularidade.

| Dimensão | Nota | Comentário |
| --- | ---: | --- |
| Funcionalidade | 9,0 | Oito categorias de presença, oportunidade, CSV novo/existente/incremento |
| Segurança | 8,0 | CSV, fórmula, prompt injection, SSRF no check_site; falta SSRF no check_whatsapp |
| Documentação | 9,0 | README, SKILL, auditoria, segurança, changelog, exemplo |
| Testes | 8,0 | 71 testes + CI; faltam evals de comportamento e gabarito rotulado |
| Compatibilidade | 8,0 | Claude Code/OpenCode/MCP; falta manifest de plugin |
| Manutenção | 9,0 | Taxonomia isolada em `FAMILIAS`; agregador novo entra em uma linha |
| Precisão verificável | 6,0 | Sete categorias determinísticas; `sem_presenca` segue sem confirmação por código |
| Comunidade | 1,0 | Repositório novo, sem estrelas ou issues |
| **Autoavaliação (v2.5.0)** | **8,0/10** | **Boa para uso real; falta medir** |
| **Auditoria externa (v2.1.0)** | **6,5/10** | **P0 de dedupe e resumo; corrigidos na v2.1.1; F1/F4 na v2.1.2** |
| **Adoção** | **2,0/10** | **Precisa de distribuição e prova social** |

## Auditoria externa

Em 10/12/2026, uma auditoria externa da v2.1.0 deu **6,5/10**. Os P0 eram:
dedupe com telefone/site vazios, fórmula do Resumo contando evidência sem
telefone e conexão/timeout marcado como fora do ar. A v2.1.1 corrigiu os três.
A v2.1.2 corrigiu F1 (site social no CSV vs XLSX) e F4 (SSRF no check_site).

Em 12/12/2026, uma auditoria interna da v2.3.0 deu **6,5/10**: o filtro "sem
site" não era verificável por código, duas das cinco colunas eram constantes, o
`% sem site` era 100% por construção e um site cercado de texto
(`www.x.com.br (fora do ar)`) passava como lead. A v2.4.0 corrigiu esses
achados e a v2.5.0 trocou o filtro por classificação.

A nota da v2.5.0 ainda depende de nova auditoria; a autoavaliação de 8,0 não
substitui a externa, e sem gabarito rotulado a precisão por categoria continua
sem número medido.

## O que falta para ser completa

1. **Evals automáticos** — há 8 casos manuais em `evals/casos.md`; falta um
   runner que execute o agente e compare a saída automaticamente.
2. **Manifest de plugin/marketplace** — facilitar instalação em um comando no
   Claude Code e em marketplaces de skills.
3. **Distribuição e prova social** — release `v2.1.2` e topics publicados;
   falta divulgação e uso por terceiros.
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

- WhatsApp: a API configurada confirma; a evidência pública é forte, mas não
  é confirmação oficial.
- Sem site: a ausência é confirmada em fontes públicas; pode existir site não
  indexado ou não publicado, por isso a regra é descartar na dúvida.
- Google Maps: layout e bloqueios mudam; não há API paga.
- Sites: 403/429 são “bloqueado”, não “fora do ar”.
- Dados públicos podem estar desatualizados.
- CSV não tem cor; a cor fica no XLSX.

## Conclusão

A prospeccao-sites está acima da média em documentação, segurança e cuidado
com o arquivo do usuário. A auditoria externa deu 6,5/10 na v2.1.0; as versões
seguintes corrigiram os P0/F1/F4 e a v2.3.0 trouxe o filtro somente sem site e
a validação de WhatsApp por API configurável. Ainda precisa de nova auditoria,
evals automáticos, plugin/marketplace e prova social.
