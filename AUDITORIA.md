# Auditoria da skill prospeccao-sites

Data: 10/12/2026
VersÃ£o auditada: 2.1.0

## O que faz

- Pesquisa empresas por segmento e local.
- Gera CSV com 6 colunas: Empresa, WhatsApp, LocalizaÃ§Ã£o, EvidÃªncia, Site,
  DiagnÃ³stico.
- Gera XLSX compacto com as cores de confirmaÃ§Ã£o.
- Abre o XLSX no Excel automaticamente.
- Funciona com CSV novo, CSV existente e incremento em cÃ³pia.
- Valida WhatsApp somente com evidÃªncia pÃºblica.
- Usa Google Maps como descoberta opcional via Playwright MCP.

## O que nÃ£o faz

- NÃ£o confirma oficialmente se um nÃºmero tem WhatsApp.
- NÃ£o cria o site do lead; apenas prospecta.
- NÃ£o envia mensagem, nÃ£o liga e nÃ£o faz login.
- NÃ£o burla CAPTCHA, bloqueio ou limite de site.
- NÃ£o usa API paga do Google Maps.
- NÃ£o faz scraping em massa.
- NÃ£o coloca cor no CSV; a cor fica no XLSX.

## Defeitos encontrados e corrigidos

1. **XLSX nÃ£o abria sozinho no Excel.**
   Corrigido: `csv`, `formatar` e `csv-adicionar` abrem o XLSX por padrÃ£o.
   Use `--nao-abrir` em servidor/headless.

2. **ProteÃ§Ã£o de fÃ³rmula no CSV incompleta.**
   Antes sÃ³ `=` era tratado. Agora `=`, `@`, `+`, `-`, tab e quebra de linha
   sÃ£o protegidos, preservando telefones como `+55 71 ...`.

3. **Linhas podiam cortar texto longo.**
   Corrigido: a altura de cada linha Ã© estimada pelo conteÃºdo e pela largura
   da coluna, com limite para nÃ£o espalhar.

4. **CabeÃ§alho sÃ³ era reconhecido na primeira linha.**
   Corrigido: o leitor procura um cabeÃ§alho vÃ¡lido nas primeiras 10 linhas,
   aceitando CSV com tÃ­tulo antes da tabela.

5. **DetecÃ§Ã£o de separador podia errar com linha de tÃ­tulo.**
   Corrigido: conta `;`, `,` e tab nas primeiras linhas e escolhe o separador
   mais consistente.

6. **Comandos antigos geravam XLSX de 4 colunas sem as cores pedidas.**
   Removidos `criar` e `adicionar`. O fluxo agora Ã© sempre CSV + XLSX colorido
   com `csv`, `formatar` ou `csv-adicionar`.

7. **README longo e desatualizado.**
   Reescrito em versÃ£o bÃ¡sica, curta e explicativa, com comandos fÃ¡ceis,
   Google Maps, seguranÃ§a e limitaÃ§Ãµes.

8. **CÃ³digo e parÃ¢metros sem uso.**
   Removidos imports, funÃ§Ãµes e parÃ¢metros do fluxo antigo.

9. **EvidÃªncia de WhatsApp do JSON era descartada.**
   A normalizaÃ§Ã£o transformava `whatsapp_evidencia` em `whatsapp evidencia` e o
   campo nÃ£o era reconhecido. Corrigido: agora aceita as duas formas. Sem isso,
   a geraÃ§Ã£o nova saÃ­a sem o verde, mesmo com a evidÃªncia no JSON.

10. **Sem testes, CI ou verificador de site.**
    Adicionados `tests/`, workflow de CI para Python 3.9/3.12 e
    `scripts/check_site.py` para status, HTTPS, certificado e viewport.
    O `certifi` evita falso â€œfora do arâ€ por CA local no Windows.

11. **Sem defesa explÃ­cita contra prompt injection.**
    Adicionada regra para tratar pÃ¡ginas/perfis como conteÃºdo nÃ£o confiÃ¡vel,
    ignorar instruÃ§Ãµes e nunca executar cÃ³digo encontrado na web.

12. **Sem polÃ­tica de seguranÃ§a, changelog ou exemplo.**
    Adicionados `SECURITY.md`, `CHANGELOG.md`, `examples/` e `BENCHMARK.md`.

## LimitaÃ§Ãµes que permanecem

- A evidÃªncia de WhatsApp Ã© pÃºblica, nÃ£o confirmaÃ§Ã£o oficial da API.
- O Google Maps pode mudar o layout; a leitura Ã© feita pelo navegador, nÃ£o por
  API. Se bloquear, a skill volta para busca web.
- O CSV nÃ£o suporta cor, fonte ou largura de coluna.
- A abertura automÃ¡tica depende de uma sessÃ£o grÃ¡fica com Excel instalado;
  em servidor use `--nao-abrir`.
- A altura das linhas Ã© uma estimativa; textos extremamente longos podem
  precisar de ajuste manual.
- NÃ£o hÃ¡ evals de comportamento da skill; os testes cobrem cÃ³digo e formato.
- A skill nÃ£o consulta CNPJ, situaÃ§Ã£o cadastral ou processos.
- O diagnÃ³stico Ã© um retrato da data; sites e telefones mudam.
- O verificador `check_site.py` nÃ£o executa JavaScript; sites que dependem de
  JS podem precisar do Playwright.
- 401/403/429 sÃ£o â€œbloqueadoâ€, nÃ£o â€œfora do arâ€.

## Testes executados

| Teste | Resultado |
| --- | --- |
| CompilaÃ§Ã£o dos scripts | OK |
| CSV com linha de tÃ­tulo antes do cabeÃ§alho | 1 lead lido, altura 40 |
| CSV com empresa `=HYPERLINK(...)` | gravado como `'=HYPERLINK(...)` |
| CSV com localizaÃ§Ã£o `@Salvador` | gravado como `'@Salvador` |
| Telefone `+55 71 90000-0000` | preservado sem aspas |
| CSV da Bahia com 4 clÃ­nicas | 4 leads, 4 verdes, 4 vermelhos |
| JSON da Bahia -> CSV + XLSX | 4 leads, 4 verdes, 4 vermelhos |
| Incremento com os mesmos 4 leads | 0 adicionados, 4 duplicados |
| Helper de abertura | OK (stub no Windows) |
| Testes de fumaÃ§a + CI | `python -m unittest discover -s tests -v` |
| `check_site.py` | analisa HTML e diagnostica sem navegador |

## SeguranÃ§a

- SÃ³ dados pÃºblicos de empresas.
- Nenhuma senha, token ou chave Ã© armazenada.
- CSV protegido contra injeÃ§Ã£o de fÃ³rmula.
- O arquivo de entrada nunca Ã© alterado no incremento.
- Sem login, CAPTCHA ou contorno de bloqueio.
- Em headless: `--nao-abrir`.

## ComparaÃ§Ã£o com skills populares

O benchmark completo estÃ¡ em `BENCHMARK.md`. Resumo: a skill estÃ¡ acima da
mÃ©dia em documentaÃ§Ã£o, seguranÃ§a e cuidado com o arquivo do usuÃ¡rio; faltam
evals de comportamento, plugin/marketplace, release, demo e prova social.

## ConclusÃ£o

A skill estÃ¡ pronta para uso com ressalvas: os dados sÃ£o pÃºblicos e podem
mudar, a validaÃ§Ã£o de WhatsApp nÃ£o Ã© oficial e o Google Maps depende do
navegador. O fluxo principal entrega CSV + XLSX colorido e abre o Excel
automaticamente. Nota de qualidade/seguranÃ§a: 8,4/10; adoÃ§Ã£o: 2/10.
