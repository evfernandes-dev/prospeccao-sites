# Auditoria da skill prospeccao-sites

Data: 10/12/2026  
Versão auditada: 2.0.0

## O que faz

- Pesquisa empresas por segmento e local.
- Gera CSV com 6 colunas: Empresa, WhatsApp, Localização, Evidência, Site,
  Diagnóstico.
- Gera XLSX compacto com as cores de confirmação.
- Abre o XLSX no Excel automaticamente.
- Funciona com CSV novo, CSV existente e incremento em cópia.
- Valida WhatsApp somente com evidência pública.
- Usa Google Maps como descoberta opcional via Playwright MCP.

## O que não faz

- Não confirma oficialmente se um número tem WhatsApp.
- Não cria o site do lead; apenas prospecta.
- Não envia mensagem, não liga e não faz login.
- Não burla CAPTCHA, bloqueio ou limite de site.
- Não usa API paga do Google Maps.
- Não faz scraping em massa.
- Não coloca cor no CSV; a cor fica no XLSX.

## Defeitos encontrados e corrigidos

1. **XLSX não abria sozinho no Excel.**  
   Corrigido: `csv`, `formatar` e `csv-adicionar` abrem o XLSX por padrão.
   Use `--nao-abrir` em servidor/headless.

2. **Proteção de fórmula no CSV incompleta.**  
   Antes só `=` era tratado. Agora `=`, `@`, `+`, `-`, tab e quebra de linha
   são protegidos, preservando telefones como `+55 71 ...`.

3. **Linhas podiam cortar texto longo.**  
   Corrigido: a altura de cada linha é estimada pelo conteúdo e pela largura
   da coluna, com limite para não espalhar.

4. **Cabeçalho só era reconhecido na primeira linha.**  
   Corrigido: o leitor procura um cabeçalho válido nas primeiras 10 linhas,
   aceitando CSV com título antes da tabela.

5. **Detecção de separador podia errar com linha de título.**  
   Corrigido: conta `;`, `,` e tab nas primeiras linhas e escolhe o separador
   mais consistente.

6. **Comandos antigos geravam XLSX de 4 colunas sem as cores pedidas.**  
   Removidos `criar` e `adicionar`. O fluxo agora é sempre CSV + XLSX colorido
   com `csv`, `formatar` ou `csv-adicionar`.

7. **README longo e desatualizado.**  
   Reescrito em versão básica, curta e explicativa, com comandos fáceis,
   Google Maps, segurança e limitações.

8. **Código e parâmetros sem uso.**  
   Removidos imports, funções e parâmetros do fluxo antigo.

9. **Evidência de WhatsApp do JSON era descartada.**  
   A normalização transformava `whatsapp_evidencia` em `whatsapp evidencia` e o
   campo não era reconhecido. Corrigido: agora aceita as duas formas. Sem isso,
   a geração nova saía sem o verde, mesmo com a evidência no JSON.

## Limitações que permanecem

- A evidência de WhatsApp é pública, não confirmação oficial da API.
- O Google Maps pode mudar o layout; a leitura é feita pelo navegador, não por
  API. Se bloquear, a skill volta para busca web.
- O CSV não suporta cor, fonte ou largura de coluna.
- A abertura automática depende de uma sessão gráfica com Excel instalado;
  em servidor use `--nao-abrir`.
- A altura das linhas é uma estimativa; textos extremamente longos podem
  precisar de ajuste manual.
- Não há suíte de testes automatizada nem CI; os testes abaixo são manuais.
- A skill não consulta CNPJ, situação cadastral ou processos.
- O diagnóstico é um retrato da data; sites e telefones mudam.

## Testes executados

| Teste | Resultado |
| --- | --- |
| Compilação dos scripts | OK |
| CSV com linha de título antes do cabeçalho | 1 lead lido, altura 40 |
| CSV com empresa `=HYPERLINK(...)` | gravado como `'=HYPERLINK(...)` |
| CSV com localização `@Salvador` | gravado como `'@Salvador` |
| Telefone `+55 71 90000-0000` | preservado sem aspas |
| CSV da Bahia com 4 clínicas | 4 leads, 4 verdes, 4 vermelhos |
| JSON da Bahia -> CSV + XLSX | 4 leads, 4 verdes, 4 vermelhos |
| Incremento com os mesmos 4 leads | 0 adicionados, 4 duplicados |
| Helper de abertura | OK (stub no Windows) |

## Segurança

- Só dados públicos de empresas.
- Nenhuma senha, token ou chave é armazenada.
- CSV protegido contra injeção de fórmula.
- O arquivo de entrada nunca é alterado no incremento.
- Sem login, CAPTCHA ou contorno de bloqueio.
- Em headless: `--nao-abrir`.

## Conclusão

A skill está pronta para uso com ressalvas: os dados são públicos e podem
mudar, a validação de WhatsApp não é oficial e o Google Maps depende do
navegador. O fluxo principal entrega CSV + XLSX colorido e abre o Excel
automaticamente.
