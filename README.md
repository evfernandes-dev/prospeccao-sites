# prospeccao-sites

A Python CLI and agent skill for turning business records into a UTF-8 CSV
and a formatted Excel workbook. The workbook includes a list of businesses
and a summary by web presence and sales opportunity. Column names and
categories are in Portuguese.

## Local export

Use Python 3.9+ in a virtual environment. From the repository root, try the
[included JSON sample](examples/dados-exemplo.json).

```sh
python -m pip install -r requirements.txt
sample=examples/dados-exemplo.json
python scripts/planilha.py csv leads.csv "$sample" --nao-abrir
python scripts/planilha.py formatar leads.csv --saida review.xlsx --nao-abrir
python scripts/planilha.py csv-adicionar leads.csv "$sample" --nao-abrir
```

- `csv` creates `leads.csv` and `leads.xlsx`. The CSV uses semicolons.
- `formatar` converts an existing CSV into a workbook.
- `csv-adicionar` writes updated copies and skips duplicate entries.
  It compares names and phone numbers, falling back to location when the
  number is missing.
- `--nao-abrir` keeps the workbook closed after export.

## Tests

```sh
python -m unittest discover -s tests
```

For OpenCode or Claude Code, install the repository as a skill in
`~/.config/opencode/skills/prospeccao-sites` or
`~/.claude/skills/prospeccao-sites`. See the [skill guide](SKILL.md).

[Changelog](CHANGELOG.md) · [Project review](AUDITORIA.md)
· [Security](SECURITY.md) · [MIT license](LICENSE)
