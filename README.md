# prospeccao-sites

Skill para prospectar empresas de qualquer segmento e gerar uma lista pronta
para vender sites. Você pede em linguagem normal; a skill pesquisa, monta o
CSV e gera um XLSX compacto e colorido.

Funciona no **Claude Code**, no **OpenCode** e em outros clientes de Agent
Skills. A pesquisa pode usar busca nativa, web fetch ou **Playwright MCP**.

## O que você recebe

- **CSV** simples, separado por `;`, com 6 colunas:
  `Empresa`, `WhatsApp`, `Localização`, `Evidência`, `Site`, `Diagnóstico`.
- **XLSX** com o mesmo conteúdo, mas formatado:
  - cabeçalho preto com letra branca;
  - WhatsApp com evidência pública em verde forte;
  - WhatsApp sem evidência normal;
  - site e diagnóstico em vermelho quando não há site funcional;
  - colunas compactas, filtro e cabeçalho congelado;
  - aba **Resumo** com os totais.
- No modo incremento, o arquivo original nunca é alterado. A skill grava em
  uma cópia.

> O CSV é texto puro: ele não guarda cor, fonte ou largura de coluna. Quem
> recebe as cores é o XLSX, gerado automaticamente junto com o CSV.

## Instalação

### OpenCode

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.config/opencode/skills/prospeccao-sites
```

No Windows (PowerShell):

```powershell
git clone https://github.com/evfernandes-dev/prospeccao-sites.git "$env:USERPROFILE\.config\opencode\skills\prospeccao-sites"
```

### Claude Code

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.claude/skills/prospeccao-sites
```

No Windows (PowerShell):

```powershell
git clone https://github.com/evfernandes-dev/prospeccao-sites.git "$env:USERPROFILE\.claude\skills\prospeccao-sites"
```

Também funciona por projeto: clone em `.opencode/skills/prospeccao-sites` ou
`.claude/skills/prospeccao-sites` na raiz do projeto.

### Requisitos

- Python 3.9 ou mais novo.
- `openpyxl`.

```bash
pip install -r requirements.txt
```

Reinicie o agente depois de instalar.

## Uso rápido

Peça em linguagem normal:

- "30 padarias em Pernambuco"
- "20 academias em Recife"
- "Clínicas em Salvador e Feira de Santana"
- "Brasil inteiro, 20 por estado"
- "Adicione essas empresas na planilha leads.csv"

A skill pesquisa, confirma os dados públicos, monta o `dados.json` e roda os
comandos abaixo por você. Se quiser rodar na mão, é só usar a tabela.

## Google Maps (opcional)

Sim, a skill pode buscar empresas no Google Maps quando o agente tiver
**Playwright MCP** ou outro navegador:

- abre `https://www.google.com/maps/search/{segmento}+{cidade}`;
- lê nome, endereço, telefone e site na ficha do lugar;
- usa o Maps como **descoberta** e confirma os dados no site da empresa;
- trata Instagram, Facebook, Linktree, iFood e Doctoralia como rede
  social/agregador, não como site próprio;
- se o Maps pedir login, mostrar CAPTCHA ou bloquear, volta para a busca web.

O telefone do Maps **não** é evidência de WhatsApp. O verde no WhatsApp continua
dependendo de um link `wa.me`, `api.whatsapp.com` ou de um botão/texto público
que diga que o número é WhatsApp.

Passo a passo e comandos de Playwright: [references/google-maps.md](references/google-maps.md).

## Comandos principais

| Objetivo | Comando |
| --- | --- |
| Criar CSV + XLSX formatado | `python scripts/planilha.py csv leads.csv dados.json` |
| Formatar um CSV que já existe | `python scripts/planilha.py formatar leads.csv` |
| Adicionar empresas a um CSV existente | `python scripts/planilha.py csv-adicionar leads.csv dados.json` |
| Criar XLSX antigo de 4 colunas | `python scripts/planilha.py criar leads.xlsx dados.json` |
| Adicionar a um XLSX antigo | `python scripts/planilha.py adicionar leads.xlsx dados.json` |

### O que cada comando gera

```text
csv leads.csv dados.json
  -> leads.csv   (dados simples)
  -> leads.xlsx  (colorido e compacto)

formatar leads.csv
  -> leads - formatado.xlsx

csv-adicionar leads.csv dados.json
  -> leads - atualizada.csv
  -> leads - atualizada.xlsx
```

Para escolher os nomes:

```bash
python scripts/planilha.py csv leads.csv dados.json --xlsx outro.xlsx
python scripts/planilha.py formatar leads.csv --saida outro.xlsx
python scripts/planilha.py csv-adicionar leads.csv dados.json --saida copia.csv --xlsx copia.xlsx
```

Duplicadas (mesma empresa + telefone ou site) são ignoradas no incremento.

## Formato do JSON

```json
[
  {
    "empresa": "Padaria Exemplo",
    "whatsapp": "+55 81 91234-5678",
    "whatsapp_evidencia": "https://wa.me/5581912345678 no site oficial",
    "localizacao": "Boa Viagem · Recife",
    "site": "https://www.padariaexemplo.com.br/menu",
    "diagnostico": "Site sem HTTPS; não responsivo"
  },
  {
    "empresa": "Mercado Sem Site",
    "whatsapp": "+55 81 3232-1010",
    "whatsapp_evidencia": "",
    "localizacao": "Pina · Recife",
    "site": "",
    "diagnostico": ""
  }
]
```

Campos aceitos: `empresa` (ou `nome`), `whatsapp` (ou `telefone`), `site`,
`whatsapp_evidencia` (ou `evidencia`), `localizacao` e `diagnostico` (ou
`motivo`).

## Compatibilidade com Claude Code, OpenCode e MCP

- O mesmo `SKILL.md` serve para Claude Code e OpenCode.
- A skill não exige um MCP específico. Ela usa a ferramenta de pesquisa que o
  agente tiver: busca nativa, web fetch ou navegador.
- Com **Playwright MCP**, o agente pode abrir as páginas e conferir
  HTTPS/viewport antes de preencher o diagnóstico:
  - `browser_navigate` para abrir a URL;
  - `browser_snapshot` para ler o conteúdo;
  - `browser_evaluate` para checar `location.protocol` e a meta viewport;
  - `browser_find` para localizar telefone, site e endereço no Google Maps.
- O Google Maps é opcional e usa o mesmo navegador. Veja a seção
  **Google Maps** acima.
- A formatação do CSV/XLSX é feita por Python e `openpyxl`, sem depender de
  MCP, navegador ou serviço externo.

## Como o diagnóstico é escrito

Abra o site quando existir e use no máximo dois problemas por linha:

- `Site fora do ar`
- `Site sem HTTPS`
- `não responsivo` (sem meta viewport)
- combinação: `Site sem HTTPS; não responsivo`
- sem site: `Sem site`

## Dúvidas comuns

**O CSV abriu tudo em uma coluna no Excel?**
Ele usa `;` como separador, que é o padrão do Excel em português. Se o seu
Excel estiver configurado com vírgula, use `Dados > Texto para Colunas` e
escolha `;`.

**O verde e o vermelho não aparecem no CSV.**
Isso é normal: CSV não guarda formatação. Abra o XLSX gerado junto.

**O arquivo está bloqueado para gravação.**
Feche o arquivo no Excel e rode o comando de novo. A skill nunca altera o
arquivo de entrada; ela cria uma cópia.

**O WhatsApp está verde, mas não tenho certeza se o número tem WhatsApp.**
O verde significa que existe evidência pública (link `wa.me`, botão de
WhatsApp ou texto da fonte). Não é confirmação oficial da API do WhatsApp.

## Limite do WhatsApp

Não dá para confirmar de forma definitiva se um número é WhatsApp. A skill só
marca como validado quando encontra evidência pública. Confirmação total
exigiria acesso oficial à API do WhatsApp — fora do escopo.

## Licença

MIT.
