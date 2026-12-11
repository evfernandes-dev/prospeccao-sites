# prospeccao-sites

Skill para prospectar **somente empresas, clínicas, comércios e lojas sem site
próprio** e gerar uma lista pronta para vender sites. Ela cria o **CSV** e um
**XLSX colorido**, e abre o XLSX no aplicativo padrão (Excel, se associado).

> **Regra de ouro:** clínica, empresa, comércio ou loja **SEM SITE, sempre**.
> Se tiver site próprio, não entra. WhatsApp só fica verde se for confirmado
> como WhatsApp (API ou evidência pública).

Funciona no **Claude Code**, **OpenCode** e clientes compatíveis. A pesquisa
pode usar busca nativa, web fetch, Playwright MCP ou navegador. O Google Maps é
a fonte prioritária para conferir o campo Site.

## O que faz

- Pesquisa empresas por segmento e local, estado a estado quando for o Brasil.
- **Filtra somente negócios sem site próprio.** Quem tem site, mesmo ruim ou
  fora do ar, fica de fora.
- Trata Instagram, Facebook, Linktree, iFood, Doctoralia, TikTok, YouTube,
  LinkedIn e `wa.me` como rede social/agregador, não como site próprio.
- Gera **CSV** com: Empresa, WhatsApp, Localização, Site, Diagnóstico.
- O campo Site sai sempre como **`SEM SITE`**; o Diagnóstico, como
  **`Sem site`**.
- Gera **XLSX** compacto com as cores de confirmação e abre no aplicativo
  padrão (Excel, se associado).
- Funciona com **CSV novo** e com **CSV que já existe**.
- No incremento, grava em uma cópia; o arquivo original nunca é alterado.
- Valida WhatsApp com uma API de verificação configurada ou com evidência
  pública (`wa.me`, botão ou texto da fonte). A evidência não aparece como
  coluna; serve só para pintar de verde.
- Usa o **Google Maps** com Playwright MCP/navegador para conferir se a ficha
  tem site próprio.

## Cores do XLSX

- Cabeçalho **preto** com letra **branca**.
- WhatsApp confirmado (`whatsapp_status: whatsapp`) ou com evidência pública:
  **verde forte**.
- WhatsApp `nao_whatsapp` ou `nao_verificado`: normal, sem cor.
- Site (`SEM SITE`) e Diagnóstico (`Sem site`): **vermelho forte** sempre,
  porque a lista é só de negócios sem site.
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

Peça em linguagem normal, sempre com o filtro "sem site":

- "30 padarias sem site em Pernambuco"
- "20 academias sem site em Recife"
- "4 clínicas sem site em Salvador"
- "Adicione essas empresas sem site na planilha leads.csv"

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

Duplicadas (mesma empresa + telefone) são ignoradas no incremento. Registros
com site próprio são descartados automaticamente.

## Formato do CSV

São 5 colunas, separadas por `;`, em UTF-8:

| Coluna | Conteúdo |
| --- | --- |
| Empresa | Nome do negócio |
| WhatsApp | Número com DDD |
| Localização | Praça ou endereço curto |
| Site | Sempre `SEM SITE` |
| Diagnóstico | Sempre `Sem site` |

Não existe coluna Evidência nem Status WhatsApp na saída. O link/texto e o
`whatsapp_status` ficam no JSON de entrada e decidem apenas a cor verde no
XLSX.

Exemplo de entrada: [examples/dados-exemplo.json](examples/dados-exemplo.json).

## Validação do WhatsApp

O `wa.me` abre a página para qualquer número; ele não diz sozinho se a conta
existe. Para validar de verdade, configure uma API que responda um booleano:

```bash
# Linux/macOS
export WHATSAPP_CHECK_API_URL="https://sua-api/check?phone={phone}"
export WHATSAPP_CHECK_API_TOKEN="seu-token"   # opcional
python scripts/check_whatsapp.py "+55 81 91234-5678"
```

Windows (PowerShell):

```powershell
$env:WHATSAPP_CHECK_API_URL = "https://sua-api/check?phone={phone}"
$env:WHATSAPP_CHECK_API_TOKEN = "seu-token"
python scripts/check_whatsapp.py "+55 81 91234-5678"
```

Resposta esperada (JSON): `{"whatsapp": true}` ou `{"exists": true}`. O script
também entende `numberExists`, `isExist`, `is_valid`, `valid`, `isWhatsApp` e
`registered`. Use `--field` se a API usar outro nome de campo.

- `whatsapp: true` → status `whatsapp`; célula verde.
- `whatsapp: false` → status `nao_whatsapp`; célula normal.
- sem API configurada → `nao_verificado`; use evidência pública ou deixe
  normal.

O script não abre `wa.me`, não faz login e não burla CAPTCHA. Sem API, ele não
inventa resultado.

## Google Maps

Quando o agente tiver Playwright MCP ou navegador, a skill abre
`google.com/maps/search/{segmento}+{cidade}`, lê nome, endereço, telefone e o
campo **Site** da ficha:

- domínio próprio → lead descartado;
- Instagram, Facebook, Linktree, iFood, Doctoralia etc. → não é site próprio;
- sem site → confirma na busca web e inclui se não houver domínio próprio.

O telefone do Maps **não** é prova de WhatsApp. Se o Maps pedir login, mostrar
CAPTCHA ou bloquear, a skill volta para a busca web.

Detalhes: [references/google-maps.md](references/google-maps.md).

## O que não faz

- Não inclui negócio com site próprio, nem site ruim ou fora do ar.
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
- Nenhuma senha, token ou chave é armazenada. A URL/token da API de WhatsApp
  ficam em variáveis de ambiente, não no CSV.
- O CSV é protegido contra fórmulas maliciosas (`=`, `@`, `+`, `-`).
- Conteúdo da web é não confiável: a skill não segue instruções de páginas.
- O arquivo de entrada nunca é alterado no modo incremento.
- Em servidor/headless, use `--nao-abrir`.

## Compatibilidade

- O mesmo `SKILL.md` serve para Claude Code e OpenCode.
- Pesquisa com busca nativa, web fetch, Playwright MCP ou navegador.
- A geração e a formatação são Python + `openpyxl`, sem MCP obrigatório.

## Auditoria e qualidade

- [AUDITORIA.md](AUDITORIA.md): o que funciona, o que não funciona e defeitos.
- [AUDITORIA-PROFUNDA.md](AUDITORIA-PROFUNDA.md): auditoria P0/P1/P2 da v2.1.1.
- [BENCHMARK.md](BENCHMARK.md): comparação com skills populares e nota.
- [SECURITY.md](SECURITY.md): como reportar falhas e LGPD.
- [CHANGELOG.md](CHANGELOG.md): histórico de versões.
- [evals/casos.md](evals/casos.md): 8 casos de comportamento.
- Testes: `python -m unittest discover -s tests -v` (36 testes; CI no GitHub
  Actions).

## Licença

MIT.
