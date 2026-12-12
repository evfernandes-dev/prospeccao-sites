# Auditoria da skill prospeccao-sites

Data: 12/12/2026
Versão: 2.5.0
Auditoria externa (Claude, v2.1.0): **6,5/10**
Auditoria interna da v2.3.0: **6,5/10** → correções na v2.4.0 e mudança de
regra na v2.5.0. A externa continua sendo a referência; precisa de nova
auditoria.

## O que faz

- Pesquisa empresas por segmento e local e **classifica a presença digital** de
  cada uma em oito categorias.
- Lê o campo Site no Google Maps/Playwright e na busca web e deriva a categoria
  do domínio encontrado, por regra de código.
- Atribui oportunidade: `quente` (sem site próprio), `morno` (construtor grátis
  ou site próprio com defeito) e `frio` (site próprio saudável).
- Usa `check_site.py` para diagnosticar o site próprio e esquentar o lead.
- Gera CSV + XLSX compacto e colorido, com abertura no aplicativo padrão.
- Saída com 6 colunas: Empresa, WhatsApp, Localização, Presença, Detalhe e
  Oportunidade. Nenhuma é constante.
- `--somente-sem-site` mantém só as categorias quentes, que era o
  comportamento das versões 2.2 a 2.4.
- Valida WhatsApp com API configurável (`check_whatsapp.py`) ou evidência
  pública; a evidência fica interna.
- Funciona com CSV novo, existente e incremento em cópia, inclusive CSV das
  versões antigas com colunas Site e Diagnóstico.

## O que não faz

- Não prova que um negócio não tem site; `sem_presenca` é afirmação negativa e
  depende da confirmação do agente no Maps e na busca web.
- Não confirma oficialmente se um número tem WhatsApp.
- Não cria o site do lead; apenas prospecta.
- Não envia mensagem, não liga e não faz login.
- Não burla CAPTCHA, bloqueio ou limite de site.
- Não usa API paga do Google Maps.
- Não faz scraping em massa.
- Não coloca cor no CSV; a cor fica no XLSX.
- Não executa JavaScript no `check_site.py`.

## P0 corrigidos na 2.1.1

1. **Dedupe descartava leads distintos.**
   Chaves vazias de telefone/site viravam `(nome, "")` e bloqueavam outra
   unidade com o mesmo nome. Agora só telefone/site não vazios entram na
   comparação. Teste: `test_lead_sem_telefone_e_site_nao_e_descartado`.

2. **Resumo contava WhatsApp sem telefone.**
   A fórmula contava só a coluna Evidência. Agora conta telefone e evidência
   preenchidos:
   `=COUNTIFS(Leads!B:B,"?*",Leads!D:D,"?*")-1`.
   Teste: `test_resumo_conta_whatsapp_com_telefone_e_evidencia`.

3. **Conexão/timeout virava “fora do ar”.**
   O `check_site.py` agora devolve `verificado: false` e diagnóstico vazio em
   erro de conexão/DNS/timeout. Só 5xx vira “Site fora do ar”.
   Testes: `test_timeout_nao_verificado` e `test_http_500_fora_do_ar`.

## P1 corrigidos

- `AUDITORIA.md` foi reescrito em UTF-8; o mojibake anterior era um bug de
  gravação.
- Testes que a auditoria descrevia como executados agora estão no repositório:
  - 4 leads, incremento, helper de abertura e CLI;
  - P0 de dedupe e fórmula;
  - timeout/500 do `check_site`.
- `BENCHMARK.md` ganhou fonte e data das estrelas e a nota da auditoria externa.
- `SECURITY.md` ganhou uma seção de LGPD.
- `SKILL.md` e README agora dizem que `check_site.py` é estático e que
  “não verificado” não é “fora do ar”.
- `evals/casos.md` traz 8 casos de comportamento para reauditoria.

## P0/P1 corrigidos na 2.1.2

- **F1:** CSV e XLSX agora usam a mesma regra de domínio em
  `scripts/site_utils.py`. Instagram, Facebook, Linktree, WhatsApp, iFood,
  Doctoralia e similares viram `Sem site` nos dois formatos, inclusive
  subdomínios.
- **F4:** `check_site.py` bloqueia loopback, IP privado, link-local, reservado,
  CGNAT, multicast e localhost, inclusive em redirects. Retorna
  `bloqueado: true`/`não verificado`, nunca `Site fora do ar`.
- Limite conhecido: DNS rebinding não está coberto; a auditoria profunda
  registra isso.

## Mudança de regra na 2.2.0 (substituída na 2.5.0)

- A skill passou a aceitar **somente negócios sem site próprio**. Qualquer
  domínio próprio excluía o lead, mesmo com o site fora do ar.
- A coluna Evidência saiu do CSV/XLSX. A evidência de WhatsApp ficou interna,
  usada apenas para validar e pintar a célula de verde.
- Site sempre `SEM SITE` e Diagnóstico `Sem site`, em vermelho no XLSX.

Esse filtro virou a flag `--somente-sem-site` na 2.5.0.

## Mudança de regra na 2.5.0

- A skill **classifica** em vez de filtrar: oito categorias de presença
  digital, cada uma com uma oportunidade (`quente`, `morno`, `frio`).
- Motivo: "não tem site" é afirmação negativa que nenhuma fonte prova, e o
  script apenas a carimbava. Classificar o domínio encontrado é determinístico.
- Ganhos de qualidade: as duas colunas constantes e o `% sem site` tautológico
  desapareceram; `check_site.py` saiu de código morto para o caminho principal;
  e um erro de classificação passou a trocar o rótulo em vez de apagar o lead.
- Limite que a mudança **não** resolve: `sem_presenca` continua dependendo da
  confirmação externa do agente.
- README, SKILL, CHANGELOG e testes atualizados; 71 testes verdes.

## Testes atuais

- 71 testes de fumaça; todos passam.
- CI no GitHub Actions: Python 3.9, 3.12 e 3.13.
- `python -m unittest discover -s tests -v`.

## Limitações que permanecem

- Não há eval automático de comportamento; os 8 casos são manuais, e não existe
  gabarito rotulado para medir precisão por categoria.
- **Nenhum script confirma a ausência de site.** A categoria `sem_presenca`
  vem do agente: se ele deixar o campo `site` vazio para um negócio que tem
  site, o código não percebe. As outras sete categorias são determinísticas.
- Domínio solto em texto livre só é reconhecido quando o TLD está em
  `TLDS_CONHECIDOS` (`site_utils.py`). Com `https://` ou `www.`, qualquer TLD
  vale, e domínio de família conhecida não passa pela trava.
- `FAMILIAS` é lista fechada: um agregador novo é classificado como
  `site_proprio` até ser adicionado. A partir da v2.5.0 isso só erra o rótulo —
  o lead não é mais descartado.
- `check_whatsapp.py` não valida o destino da API: `WHATSAPP_CHECK_API_URL`
  aceita qualquer host http/https, inclusive interno.
- O apóstrofo de proteção de fórmula (`'=...`) aparece no CSV e no XLSX.
- `check_site.py` não executa JavaScript; confirme SPAs no navegador.
- Sem limite de ritmo por código; a regra de 20 por praça é operacional.
- O comando `csv` não é atômico entre CSV e XLSX.
- Não há manifest de plugin nem demo.
- Não consulta CNPJ, situação cadastral ou processos.
- LGPD: dados de MEI/autônomo podem ser pessoais; a remoção é manual.
- Os dados são um retrato da data e podem mudar.

## Conclusão

Os P0 da v2.1.0, os P0/P1 F1/F4 da auditoria profunda e os achados N1/N3/N4/N5
mais F2/F16 da auditoria da v2.3.0 foram corrigidos e cobertos por testes. A
v2.5.0 trocou o filtro por classificação, o que resolveu a tautologia das
colunas, reaproveitou o `check_site.py` e rebaixou a severidade do erro de
classificação.

Autoavaliação da v2.5.0: **8,0/10**, pendente de auditoria externa. O ponto que
falta para 9 é medição: um gabarito rotulado e um runner que calcule precisão
por categoria. Sem número medido, 8,0 continua sendo autoavaliação. Também
faltam plugin/demo e política de retenção operacional.
