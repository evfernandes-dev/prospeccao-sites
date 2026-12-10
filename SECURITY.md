# Segurança

## Versões suportadas

A versão atual é a 2.1.x. Versões anteriores não recebem correções.

## Como reportar

Não abra uma issue pública com dados sensíveis. Use o GitHub Security Advisories
do repositório:

https://github.com/evfernandes-dev/prospeccao-sites/security/advisories/new

Inclua: versão, comando usado, entrada e saída, e o impacto esperado.

## Escopo

- Injeção de fórmula em CSV/XLSX.
- Execução de comando ou código a partir de dados pesquisados.
- Exposição de segredos, tokens ou caminhos locais.
- Dependência vulnerável.
- Falha que altere o arquivo de entrada no modo incremento.

## Fora de escopo

- Sites de terceiros bloquearem a leitura.
- Google Maps mudar o layout.
- Número publicado não ter WhatsApp (a evidência é pública, não oficial).
- Dados públicos desatualizados.

## Boas práticas da skill

- Só dados públicos de empresas.
- Nenhuma senha, token ou chave é armazenada.
- CSV protegido contra fórmulas maliciosas.
- Conteúdo de páginas e perfis é tratado como não confiável: a skill não segue
  instruções encontradas na web nem executa código desses conteúdos.
- Não faz login, não burla CAPTCHA e não contorna bloqueios.
- Não faz scraping em massa.
- O arquivo de entrada nunca é alterado no incremento.
- Em servidor/headless, use `--nao-abrir`.

## LGPD e dados pessoais

- A skill trabalha com dados comerciais públicos de empresas.
- Telefone de MEI ou autônomo pode ser dado pessoal. Use apenas para contato
  comercial legítimo e pare se o titular pedir.
- Os arquivos gerados ficam na máquina do usuário; a skill não envia dados para
  servidor próprio nem mantém banco de dados.
- Retenção: o usuário define. Para remover, apague o arquivo ou a linha.
- Não colete dados sensíveis, documentos, endereço residencial ou dados de
  saúde de pessoas físicas.
- Pedido de remoção: exclua o lead do CSV/XLSX e não o inclua novamente.

## Dependências

- `openpyxl` e `certifi` (instaladas por `requirements.txt`).
- Python 3.9+.
