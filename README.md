# prospeccao-sites

Skill de prospecção para qualquer segmento. Escolha o segmento (padaria,
clínica, academia...) e o escopo (cidade, estado, vários estados ou Brasil
inteiro) e receba uma planilha XLSX com **Empresa**, **WhatsApp**, **Site** e
**Diagnóstico** — pronta para vender sites.

Versão genérica da [clinic-finder](https://github.com/evfernandes-dev/clinic-finder).
Funciona como Agent Skill no **Claude Code**, **OpenCode** e clientes compatíveis.

## O que faz

- Pesquisa empresas por segmento e local, estado a estado quando o escopo é o Brasil.
- Marca WhatsApp com fundo verde **só quando há evidência pública** (`wa.me`, botão de WhatsApp no perfil ou texto da fonte).
- Mostra apenas o domínio do site, em azul e clicável. Sem site vira `Sem site`.
- Escreve um diagnóstico curto por linha: `Site sem HTTPS; não responsivo`, `Site fora do ar`, `Sem site`.
- Cria a aba **Resumo** com fórmulas: total de leads, sem site, com site e % sem site.
- No modo incremento, copia a planilha do usuário e grava as novas linhas na cópia. **O arquivo original nunca é alterado.**

## Instalação

### OpenCode

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.config/opencode/skills/prospeccao-sites
```

### Claude Code

```bash
git clone https://github.com/evfernandes-dev/prospeccao-sites.git ~/.claude/skills/prospeccao-sites
```

Também funciona por projeto: clone em `.opencode/skills/prospeccao-sites` ou
`.claude/skills/prospeccao-sites` na raiz do projeto.

Requisitos: Python 3.9+ e `pip install openpyxl`. Reinicie o agente depois.

## Como usar

Peça em linguagem normal:

- "30 padarias em Pernambuco"
- "20 academias em Recife"
- "Clínicas em Salvador e Feira de Santana"
- "Brasil inteiro, 20 por estado"
- "Adicione essas empresas na planilha leads.xlsx"

**Brasil inteiro:** a skill pesquisa estado a estado e sugere um limite de
20 empresas por estado. Vários estados seguem a mesma lógica, um por vez.

## A planilha

| Coluna | Conteúdo |
| --- | --- |
| Empresa | Nome do negócio |
| WhatsApp | Número com fundo verde só quando validado por evidência pública |
| Site | Só o domínio, azul e clicável; `Sem site` quando não tem |
| Diagnóstico | Motivo curto por linha |

A aba **Resumo** calcula por fórmula: total de leads, leads sem site, leads com
site e % sem site.

## Incremento

Anexe a planilha existente e peça novas empresas. A skill gera um arquivo novo
(`planilha - atualizada.xlsx`) com as linhas adicionadas; duplicadas (mesma
empresa + telefone ou site) são ignoradas. O original fica intacto.

## Comandos manuais

```bash
# planilha nova a partir de um JSON
python scripts/planilha.py criar saida.xlsx dados.json

# adicionar a uma existente (grava em cópia)
python scripts/planilha.py adicionar existente.xlsx dados.json
python scripts/planilha.py adicionar existente.xlsx dados.json --saida outra.xlsx
```

Formato do JSON (campos extras aceitos: `nome`, `telefone`, `evidencia`, `motivo`):

```json
[
  {
    "empresa": "Padaria Exemplo",
    "whatsapp": "+55 81 91234-5678",
    "whatsapp_evidencia": "https://wa.me/5581912345678 no site oficial",
    "site": "padariaexemplo.com.br",
    "diagnostico": "Site sem HTTPS; não responsivo"
  }
]
```

## Limite do WhatsApp

Não dá para confirmar de forma definitiva se um número é WhatsApp. A skill só
marca como validado quando encontra evidência pública. Confirmação total
exigiria acesso oficial à API do WhatsApp — fora do escopo.

## Personalização

Para a coluna se chamar `Padaria`, `Clínica` etc., troque `"Empresa"` em
`HEADERS` e nos rótulos de `scripts/planilha.py`.

## Licença

MIT.
