# promptlint-cli

Structural linter for markdown prompt files. It walks the heading tree, flags
empty sections, duplicate titles and oversized lines, and keeps every file
under a token budget so prompts stay cheap to run.

## Quick start

```console
$ python -m promptlint prompts/*.md --max-tokens 800
prompts/triage.md:7: duplicate-heading: 'Rules' repeats line 3
prompts/triage.md:12: empty-section: section 'Escalation' has no content
prompts/summarise.md:1: token-budget: ~914 tokens, budget 800
3 problem(s) in 2 file(s)
$ echo $?
1
```

Exit code 0 means the files are clean, 1 means findings, 2 means a file could
not be read or a flag value was rejected.

## Rules

| rule | trigger |
| --- | --- |
| `empty-section` | heading with no text of its own and no deeper headings beneath it |
| `duplicate-heading` | heading text repeats, compared case- and space-insensitively |
| `long-line` | line longer than `--max-line` characters |
| `token-budget` | `ceil(chars / 4)` estimate above `--max-tokens` |

Headings and long lines inside fenced code blocks are skipped, so examples can
be as wide as they need to be.

## Options

| flag | default | meaning |
| --- | --- | --- |
| `--max-tokens` | `800` | per-file token budget |
| `--max-line` | `200` | maximum characters per line |
| `--json` | off | print findings as a JSON array |
| `--quiet` | off | suppress output, keep the exit code |

## JSON output

```console
$ python -m promptlint prompts/*.md --json
[
  {
    "path": "prompts/triage.md",
    "line": 12,
    "rule": "empty-section",
    "message": "section 'Escalation' has no content"
  }
]
```

## Nightly cron check

```cron
15 3 * * * cd /srv/prompts && python -m promptlint prompts/*.md --quiet || logger -t promptlint "prompt files need work"
```

## Project layout

```
promptlint.py     rules, token estimate and CLI
tests/            unittest suite
```

## Development

```console
$ python -m unittest discover -s tests -v
$ python -m py_compile promptlint.py
```

## Limitations

The token estimate is a character heuristic, not a real tokenizer. Front matter
and inline HTML are treated as ordinary body text. MIT licensed, see LICENSE.

Source: https://github.com/lad19999991dlav/promptlint-cli
