# prospeccao-sites

Skill para prospectar empresas de qualquer segmento e gerar uma lista pronta
para vender sites. Ela cria o **CSV** e um **XLSX colorido**, e abre o XLSX no
aplicativo padrão (Excel, se associado).

Funciona no **Claude Code**, **OpenCode** e clientes compatíveis. A pesquisa
pode usar busca nativa, web fetch ou **Playwright MCP**.

## O que faz

- Pesquisa empresas por segmento e local, estado a estado quando for o Brasil.
- Gera **CSV** com: Empresa, WhatsApp, Localização, Evidência, Site, Diagnóstico.
- Gera **XLSX** compacto com as cores de confirmação e abre no aplicativo
  padrão (Excel, se associado).
- Funciona com **CSV novo** e com **CSV que já existe**.
- No incremento, grava em uma cópia; o arquivo original nunca é alterado.
- Valida WhatsApp apenas com evidência pública (`wa.me`, botão ou texto da fonte).
- Pode usar o **Google Maps** como descoberta quando houver Playwright MCP.

## Cores do XLSX

- Cabeçalho **preto** com letra **branca**.
- WhatsApp com evidência pública: **verde forte**.
- WhatsApp sem evidência: normal.
- Site e Diagnóstico: **vermelho forte** quando não há site funcional.
- Colunas compactas, filtro, cabeçalho congelado e aba **Resumo**.

> O CSV é texto puro e não guarda cor. As cores ficam no XLSX, que é aberto
> automaticamente. Use `--nao-abrir` para desativar a abertura.

## Instalação

### OpenCode

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.config/opencode/skills/prospeccao-sites
```

### Claude Code

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.claude/skills/prospeccao-sites
```

Windows (PowerShell):

```powershell
git clone https://github.com/evfernandes-dev/prospeccao-sites.git "$env:USERPROFILE\.config\opencode\skills\prospeccao-sites"
```

Também funciona por projeto: clone em `.opencode/skills/prospeccao-sites` ou
`.claude/skills/prospeccao-sites`.

Requisitos: Python 3.9+ e `openpyxl`.

```bash
pip install -r requirements.txt
```

Reinicie o agente depois de instalar.

## Como usar

Peça em linguagem normal:

- "30 padarias em Pernambuco"
- "20 academias em Recife"
- "4 clínicas em Salvador"
- "Adicione essas empresas na planilha leads.csv"

A skill roda os comandos por você. Para rodar na mão:

| Objetivo | Comando |
| --- | --- |
| Criar CSV + XLSX | `python scripts/planilha.py csv leads.csv dados.json` |
| Formatar CSV existente | `python scripts/planilha.py formatar leads.csv` |
| Adicionar a CSV existente | `python scripts/planilha.py csv-adicionar leads.csv dados.json` |

Saídas:

```text
csv leads.csv dados.json       -> leads.csv + leads.xlsx
formatar leads.csv             -> leads - formatado.xlsx
csv-adicionar leads.csv ...    -> leads - atualizada.csv + .xlsx
```

Opções úteis:

```bash
python scripts/planilha.py csv leads.csv dados.json --xlsx outro.xlsx
python scripts/planilha.py formatar leads.csv --saida outro.xlsx
python scripts/planilha.py csv-adicionar leads.csv dados.json --saida copia.csv
python scripts/planilha.py csv leads.csv dados.json --nao-abrir
```

Duplicadas (mesma empresa + telefone ou site) são ignoradas no incremento.

Diagnóstico sem navegador:

```bash
python scripts/check_site.py https://site-da-empresa.com.br
```

O verificador é estático: não executa JavaScript. Se vier `verificado: false`,
não marque como fora do ar; tente de novo ou use o navegador. Se vier
`bloqueado: true` (401/403/429), também não é fora do ar.

Exemplo de entrada: [examples/dados-exemplo.json](examples/dados-exemplo.json).

## Google Maps

Quando o agente tiver Playwright MCP, a skill pode abrir
`google.com/maps/search/{segmento}+{cidade}`, ler nome, endereço, telefone e
site da ficha e confirmar no site da empresa. Instagram, Facebook, Linktree,
iFood e Doctoralia contam como rede social, não como site próprio.

O telefone do Maps **não** é prova de WhatsApp. Se o Maps pedir login, mostrar
CAPTCHA ou bloquear, a skill volta para a busca web.

Detalhes: [references/google-maps.md](references/google-maps.md).

## O que não faz

- Não confirma oficialmente se um número tem WhatsApp.
- Não cria o site do lead; só prospecta.
- Não envia mensagem, não liga e não faz login.
- Não burla CAPTCHA, bloqueio ou limite de site.
- Não usa API paga do Google Maps.
- Não faz scraping em massa.
- Não coloca cor no CSV; isso é papel do XLSX.

## Segurança

- Só dados públicos de empresas.
- Telefone de MEI/autônomo pode ser dado pessoal: use só para contato comercial
  e remova se o titular pedir.
- Nenhuma senha, token ou chave é armazenada.
- O CSV é protegido contra fórmulas maliciosas (`=`, `@`, `+`, `-`).
- Conteúdo da web é não confiável: a skill não segue instruções de páginas.
- O arquivo de entrada nunca é alterado no modo incremento.
- Em servidor/headless, use `--nao-abrir`.

## Compatibilidade

- O mesmo `SKILL.md` serve para Claude Code e OpenCode.
- Pesquisa com busca nativa, web fetch ou Playwright MCP.
- A geração e a formatação são Python + `openpyxl`, sem MCP obrigatório.

## Auditoria e qualidade

- [AUDITORIA.md](AUDITORIA.md): o que funciona, o que não funciona e defeitos.
- [AUDITORIA-PROFUNDA.md](AUDITORIA-PROFUNDA.md): auditoria P0/P1/P2 da v2.1.1.
- [BENCHMARK.md](BENCHMARK.md): comparação com skills populares e nota.
- [SECURITY.md](SECURITY.md): como reportar falhas e LGPD.
- [CHANGELOG.md](CHANGELOG.md): histórico de versões.
- [evals/casos.md](evals/casos.md): 8 casos de comportamento.
- Testes: `python -m unittest discover -s tests -v` (CI no GitHub Actions).

## Licença

MIT.
