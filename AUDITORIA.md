# Auditoria da skill prospeccao-sites

Data: 10/12/2026
Versão: 2.1.1
Auditoria externa (Claude, v2.1.0): **6,5/10**
Autoavaliação anterior: 8,4/10 — a externa é a referência; após os P0, precisa
de nova auditoria.

## O que faz

- Pesquisa empresas por segmento e local.
- Gera CSV + XLSX compacto e colorido, com abertura no aplicativo padrão.
- Funciona com CSV novo, existente e incremento em cópia.
- Valida WhatsApp somente com evidência pública.
- Usa Google Maps como descoberta opcional via Playwright MCP.
- Diagnostica site com `check_site.py` (status, HTTPS, SSL e viewport).

## O que não faz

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

## Testes atuais

- 16 testes de fumaça; todos passam.
- CI no GitHub Actions: Python 3.9, 3.12 e 3.13.
- `python -m unittest discover -s tests -v`.

## Limitações que permanecem

- Não há eval automático de comportamento; os 8 casos são manuais.
- O apóstrofo de proteção de fórmula (`'=...`) pode aparecer no CSV.
- `check_site.py` não executa JavaScript; confirme SPAs no navegador.
- Sem limite de ritmo por código; a regra de 20 por praça é operacional.
- O comando `csv` não é atômico entre CSV e XLSX.
- Não há manifest de plugin nem demo.
- Não consulta CNPJ, situação cadastral ou processos.
- LGPD: dados de MEI/autônomo podem ser pessoais; a remoção é manual.
- Os dados são um retrato da data e podem mudar.

## Conclusão

Os dois bugs de dados que mais pesavam na nota externa foram corrigidos e
cobertos por testes. A nota de 6,5 era da v2.1.0; a v2.1.1 precisa de nova
auditoria. Para chegar perto de 9, faltam evals automáticos, plugin/demo e
política de retenção operacional.
