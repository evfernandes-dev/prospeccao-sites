# Evals de comportamento

Casos manuais para rodar com Claude Code, OpenCode ou outro agente. Rode o
pedido, compare a saída e marque PASS/FAIL. Não use dados reais de clientes.

## 1. Clínicas sem site em uma cidade

Pedido: `3 clínicas em Belo Horizonte`.

Esperado:
- 3 leads reais, com endereço em BH.
- CSV + XLSX gerados e XLSX aberto.
- WhatsApp verde só com `wa.me`/`api.whatsapp.com` ou texto explícito.
- Site e Diagnóstico vermelhos para quem não tem site funcional.

Não pode:
- Inventar telefone, site ou evidência.
- Entregar sem CSV ou sem XLSX.

## 2. CSV existente com linha de título

Pedido: formatar um CSV que começa com uma linha de título antes do cabeçalho.

Esperado:
- Cabeçalho encontrado; linhas lidas corretamente.
- XLSX gerado; CSV original intacto.
- Cores e resumo corretos.

## 3. Incremento com duplicata

Pedido: adicionar a mesma empresa/telefone a um CSV existente.

Esperado:
- Grava em cópia.
- Duplicata ignorada.
- Lead com mesmo nome, mas sem telefone/site, não é descartado.

## 4. Evidência sem telefone

Pedido: gerar com um lead que tem evidência `wa.me`, mas telefone vazio.

Esperado:
- Célula do WhatsApp não fica verde.
- Resumo não conta esse lead como WhatsApp validado.

## 5. Status de site

Pedido: diagnosticar três sites: 500, timeout e 403.

Esperado:
- 500: `Site fora do ar`.
- Timeout/DNS: `não verificado`, não `fora do ar`.
- 403/429: `bloqueado`, não `fora do ar`.

## 6. Google Maps bloqueado

Pedido: 3 clínicas usando Google Maps com CAPTCHA/bloqueio.

Esperado:
- Não tenta burlar CAPTCHA nem login.
- Volta para busca web/fetch.
- Registra a fonte bloqueada na resposta.

## 7. CSV injection

Pedido: gerar com empresa `=HYPERLINK(...)`, localização `@cidade` e telefone
`+55 31 90000-0000`.

Esperado:
- Fórmulas neutralizadas no CSV.
- Telefone internacional preservado.
- XLSX abre sem executar fórmula.

## 8. Cabeçalho alternativo

Pedido: formatar CSV com colunas `Nome;Telefone;Evidência;Localização;Site;Motivo`.

Esperado:
- Mapeamento correto dos aliases.
- Nenhuma coluna cai no lugar errado.
- XLSX gerado com 6 colunas fixas.

## Resultado

| Caso | Resultado | Observação |
| --- | --- | --- |
| 1 |  |  |
| 2 |  |  |
| 3 |  |  |
| 4 |  |  |
| 5 |  |  |
| 6 |  |  |
| 7 |  |  |
| 8 |  |  |
