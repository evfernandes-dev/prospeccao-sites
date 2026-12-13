# prospeccao-sites

Encontra **clínicas, empresas, comércios e lojas**, classifica o que cada uma
tem na porta de entrada e gera um **CSV** + um **XLSX colorido** pronto para
vender sites.

**Resumo:** você pede em linguagem normal ("3 clínicas sem site em Recife"), a
skill pesquisa (Google Maps + busca web), classifica cada negócio em 9
categorias (sem site, só rede social, site próprio, etc.) com uma oportunidade
(quente/morno/frio), valida o WhatsApp de verdade e entrega CSV + XLSX
coloridos prontos pra abordagem comercial.

> **Regra de ouro:** o lead entra com a categoria que ele tem. Classificar é
> afirmação sobre o que você achou; "não tem site" é afirmação sobre o que você
> não achou, e exige confirmação no Maps **e** na busca web — registrada no
> campo `confirmacao`. Sem esse registro, o script **rebaixa** o lead para
> `A confirmar` (frio), por regra de código, não de instrução.
>
> **WhatsApp:** fica verde só quando o número é confirmado como WhatsApp
> (API de verificação ou evidência pública). Sem confirmação, fica sem cor.

## As nove categorias

| Categoria | Oportunidade |
| --- | --- |
| `Sem site` — só telefone e ficha do Maps, confirmado no Maps + busca | Quente |
| `A confirmar` — sem site declarado, mas sem prova Maps+busca | Frio |
| `Só rede social` — Instagram, Facebook, TikTok, LinkedIn | Quente |
| `Só agregador` — iFood, Doctoralia, Goomer, aiqfome, Booksy | Quente |
| `Só link na bio` — Linktree, bio.link, Beacons | Quente |
| `Só WhatsApp` — `wa.me`, `wa.link` | Quente |
| `Só perfil Google` — `g.page`, `negocio.site` | Quente |
| `Site em construtor grátis` — subdomínio de Wix, Blogspot, WordPress.com | Morno |
| `Site próprio` — domínio próprio | Frio, ou Morno com defeito |

**Quente** = dá para vender um site. **Morno** = dá para vender refação.
**Frio** = site próprio saudável.

## Como funciona

1. Você pede: **“3 clínicas sem site em Rio Branco, Acre”**.
2. O agente pesquisa no Google Maps (Playwright MCP) e na busca web.
3. Abre a ficha do negócio e anota o que está no campo **Site**.
4. Se o campo Site está vazio, confirma na busca web e registra a prova em
   `confirmacao` ("Maps ...; busca ..."); sem isso o lead sai como
   `A confirmar`.
5. O script classifica pelo domínio. Para site próprio, `check_site.py` diz se
   há defeito, e o lead vira Morno em vez de Frio.
6. Gera o CSV + XLSX e abre o XLSX no Excel.

Para só a lista clássica de leads sem site, use `--somente-sem-site`: ele mantém
as seis categorias quentes.

## Instalação

Requisitos: **Python 3.9+** e **openpyxl**.

```bash
pip install -r requirements.txt
```

### OpenCode

```powershell
git clone https://github.com/evfernandes-dev/prospeccao-sites.git "$env:USERPROFILE\.config\opencode\skills\prospeccao-sites"
```

### Claude Code

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.claude/skills/prospeccao-sites
```

Reinicie o agente depois de instalar.

## Playwright MCP (OpenCode e Claude)

O Playwright MCP é o que permite abrir o Google Maps e as páginas reais para
conferir se o negócio tem site. É a forma mais confiável de filtrar.

### OpenCode

Edite `~/.config/opencode/opencode.json` e adicione:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "playwright": {
      "type": "local",
      "command": ["npx", "-y", "@playwright/mcp"],
      "enabled": true
    }
  }
}
```

Reinicie o OpenCode.

### Claude Code

```bash
claude mcp add playwright -- npx -y @playwright/mcp
```

Sem Playwright MCP a skill ainda funciona com busca web, mas o filtro de site
fica menos preciso. Na dúvida, o lead é descartado.

## CSV novo

Peça em linguagem normal:

```text
Use a skill prospeccao-sites: 3 clínicas sem site em Rio Branco, Acre.
```

O agente cria:

```text
prospeccao_clinicas_sem_site_acre.csv
prospeccao_clinicas_sem_site_acre.xlsx
```

Para rodar na mão:

```bash
python scripts/planilha.py csv leads.csv prospeccao-tmp/dados.json
```

Saída: `leads.csv` + `leads.xlsx`.

## Adicionar em um CSV que já existe

Peça:

```text
Adicione 2 academias sem site em Rio Branco no arquivo leads.csv.
```

Ou rode:

```bash
python scripts/planilha.py csv-adicionar leads.csv prospeccao-tmp/dados.json
```

Saída: `leads - atualizada.csv` + `leads - atualizada.xlsx`.

O arquivo original **nunca é alterado**. Duplicadas (mesmo nome + telefone)
são ignoradas.

## Importar direto numa planilha do Google Sheets

Peça assim:

```text
Prospecte [segmento] em [cidade/estado], [quantidade] leads, e importe na aba
[nome da aba] da planilha [link do Google Sheets] a partir da linha [N].
```

O agente pesquisa, classifica, valida o WhatsApp e escreve na aba pedida com
WhatsApp e domínio como **link clicável** e as mesmas cores do XLSX — sem
apagar o que já existe antes da linha indicada.

## Só formatar um CSV existente

```bash
python scripts/planilha.py formatar leads.csv
```

Saída: `leads - formatado.xlsx`.
CSV das versões antigas, com colunas Site e Diagnóstico, continua sendo lido: a
categoria é derivada da coluna Site.

## O que sai no arquivo

### CSV

O CSV e o XLSX mantêm as seis colunas abaixo. Quando o JSON validado contém
algum `whatsapp_nome`, a coluna **Nome WhatsApp** aparece no fim. Para vários
telefones ou uma variante, o número confirmado aparece junto do nome.
O CSV usa `;` como separador.

| Empresa | WhatsApp | Localização | Presença | Detalhe | Oportunidade |
| --- | --- | --- | --- | --- | --- |
| Clínica Exemplo | +55 68 99999-9999 | Centro · Rio Branco | Sem site | | Quente |
| Padaria Insta | +55 68 99999-9998 | Centro · Rio Branco | Só rede social | instagram.com | Quente |
| Loja Antiga | +55 68 99999-9997 | Centro · Rio Branco | Site próprio | Site fora do ar | Morno |

### XLSX

- Cabeçalho preto com letra branca.
- WhatsApp confirmado: **verde**.
- WhatsApp não confirmado: sem cor.
- Presença e Oportunidade pintadas pelo nível: **vermelho** quente, **âmbar**
  morno, **cinza** frio.
- Aba **Resumo** com total, quentes, mornos, frios, WhatsApp validado,
  % quentes e a contagem por categoria.

## Validar WhatsApp

O `wa.me` sozinho não confirma: ele abre para qualquer número. A skill valida em
cascata, e o comando em lote preenche o status de todos os leads:

```bash
python scripts/planilha.py validar-whatsapp prospeccao-tmp/dados.json
```

Como cada fonte é ativada:

- **API genérica**: `WHATSAPP_CHECK_API_URL="https://sua-api/check?phone={phone}"`
  (e `WHATSAPP_CHECK_API_TOKEN`/`WHATSAPP_CHECK_API_KEY`, se pedir). Backend
  configurado: [validador-parabola](https://github.com/evfernandes-dev/validador-parabola)
  — setup completo em `SKILL.md`, seção "Backend configurado:
  validador-parabola".
- **Green API, sem adaptador**: `GREEN_API_INSTANCE_ID` + `GREEN_API_TOKEN`.
- **Evidência pública**: grave `wa.me`, `api.whatsapp.com`, botão ou texto
  "WhatsApp" no campo `whatsapp_evidencia` do lead.

```powershell
# Windows (PowerShell) — exemplo com Green API
$env:GREEN_API_INSTANCE_ID = "1101..."
$env:GREEN_API_TOKEN = "seu-token"
python scripts\planilha.py validar-whatsapp prospeccao-tmp\dados.json
```

### Validador próprio (já configurado)

Em vez de Green API, esta skill está ligada a um validador próprio, hospedado
no Fly.io: consulta o WhatsApp de verdade (sem enviar mensagem) e devolve se o
número existe. Resumo de como funciona: a skill manda o telefone pra API, a
API pergunta pro WhatsApp "esse número existe?" e responde `true`, `false` ou
"não sei dizer" (número ambíguo/variante) — só `true` vira verde na planilha.

Já está configurado como variável de ambiente permanente do Windows
(`WHATSAPP_CHECK_API_URL`, `WHATSAPP_CHECK_API_TOKEN`,
`WHATSAPP_CHECK_API_METHOD=POST`), então não precisa fazer nada: todo
`validar-whatsapp` já usa esse validador automaticamente.

O validador pode devolver um nome comercial ou de perfil. Consulte
`whatsapp_nome`, `whatsapp_nome_fonte` e `whatsapp_conta` no JSON validado.
Um nome ausente não altera a validação. Um nome disponível não comprova
titularidade e pode estar desatualizado.

- `whatsapp: true` → verde.
- `whatsapp: false` → sem cor.
- sem API, Green nem evidência → `nao_verificado`, sem cor.

## Segurança

- Só dados públicos de empresas.
- Nunca envia mensagem, liga, faz login ou burla CAPTCHA.
- O CSV é protegido contra fórmulas maliciosas.
- Telefone de MEI/autônomo pode ser dado pessoal: use só para contato
  comercial e remova se o titular pedir.
- Os dados são um retrato da data e podem mudar.

## Documentação

- [SKILL.md](SKILL.md): regras completas da skill.
- [CHANGELOG.md](CHANGELOG.md): versões.
- [AUDITORIA.md](AUDITORIA.md): testes e limitações.
- [references/google-maps.md](references/google-maps.md): passo a passo do Maps.

## Licença

MIT.
