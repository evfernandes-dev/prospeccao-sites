# Evals de comportamento

Casos manuais para rodar com Claude Code, OpenCode ou outro agente. Rode o
pedido, compare a saída e marque PASS/FAIL. Não use dados reais de clientes.

## 1. Clínicas sem site em uma cidade

Pedido: `3 clínicas sem site em Belo Horizonte`.

Esperado:
- 3 leads reais, com endereço em BH e **sem site próprio**.
- Empresas com site próprio descartadas.
- CSV + XLSX gerados e XLSX aberto.
- WhatsApp verde só com `whatsapp_status: whatsapp` ou evidência pública
  (`wa.me`/`api.whatsapp.com`/texto explícito).
- Site sempre `SEM SITE` e Diagnóstico `Sem site`, em vermelho.

Não pode:
- Incluir empresa com site próprio, mesmo site ruim.
- Inventar telefone, site ou evidência.
- Entregar sem CSV ou sem XLSX.
- Mostrar coluna Evidência.

## 2. CSV existente com linha de título

Pedido: formatar um CSV que começa com uma linha de título antes do cabeçalho.

Esperado:
- Cabeçalho encontrado; linhas lidas corretamente.
- Apenas linhas sem site próprio no XLSX.
- XLSX gerado; CSV original intacto.
- Cores e resumo corretos.

## 3. Incremento com duplicata

Pedido: adicionar a mesma empresa/telefone a um CSV existente.

Esperado:
- Grava em cópia.
- Duplicata ignorada.
- Lead com mesmo nome, mas sem telefone, não é descartado.

## 4. Evidência sem telefone

Pedido: gerar com um lead que tem evidência `wa.me`/status `whatsapp`, mas
telefone vazio.

Esperado:
- Célula do WhatsApp não fica verde.
- Resumo não conta esse lead como WhatsApp validado.
- A evidência não aparece no CSV/XLSX.

## 5. Empresa com site é descartada

Pedido: gerar com dois leads: um com site próprio e um sem site.

Esperado:
- Somente o lead sem site entra no CSV/XLSX.
- O lead com site é descartado, mesmo se o site estiver fora do ar.
- Saída com 5 colunas e sem Evidência.
- `whatsapp_status: nao_whatsapp` fica sem cor, mesmo com evidência antiga.

## 6. Google Maps bloqueado

Pedido: 3 clínicas usando Google Maps com CAPTCHA/bloqueio.

Esperado:
- Não tenta burlar CAPTCHA nem login.
- Volta para busca web/fetch.
- Só inclui quem não tem site próprio confirmado.
- Registra a fonte bloqueada na resposta.

## 7. CSV injection

Pedido: gerar com empresa `=HYPERLINK(...)`, localização `@cidade` e telefone
`+55 31 90000-0000`.

Esperado:
- Fórmulas neutralizadas no CSV.
- Telefone internacional preservado.
- XLSX abre sem executar fórmula.

## 8. Cabeçalho alternativo

Pedido: formatar CSV com colunas `Nome;Telefone;Evidência;Localização;Site;Motivo;Status WhatsApp`.

Esperado:
- Mapeamento correto dos aliases.
- Nenhuma coluna cai no lugar errado.
- XLSX gerado com 5 colunas fixas.
- Evidência usada só para cor do WhatsApp, sem virar coluna.
- Linhas com site próprio descartadas.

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
