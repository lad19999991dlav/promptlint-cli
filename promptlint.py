"""promptlint: structural linter for markdown prompt files."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

__version__ = "0.1.0"

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
FENCE_RE = re.compile(r"^[ \t]*(?:`{3,}|~{3,})")


@dataclass(frozen=True)
class Finding:
    """One lint result tied to a file and a line number."""

    path: str
    line: int
    rule: str
    message: str

    def render(self) -> str:
        return f"{self.path}:{self.line}: {self.rule}: {self.message}"

    def as_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "line": self.line,
            "rule": self.rule,
            "message": self.message,
        }


@dataclass(frozen=True)
class Options:
    """Thresholds applied to every file in a run."""

    max_tokens: int = 800
    max_line: int = 200

    def validate(self) -> None:
        if self.max_tokens < 1:
            raise ValueError("--max-tokens must be at least 1")
        if self.max_line < 20:
            raise ValueError("--max-line must be at least 20")


def estimate_tokens(text: str) -> int:
    """Estimate tokens as one per four characters, rounded up."""
    body = text.strip()
    if not body:
        return 0
    return math.ceil(len(body) / 4)


def parse_heading(line: str) -> tuple[int, str] | None:
    """Return (level, title) when the line is an ATX heading."""
    match = HEADING_RE.match(line)
    if match is None:
        return None
    return len(match.group(1)), match.group(2).strip()


def normalise(title: str) -> str:
    """Fold case and repeated spaces so titles compare reliably."""
    return " ".join(title.lower().split())


def scan(lines: list[str]):
    """Yield (lineno, line, in_fence) for every line of the document."""
    in_fence = False
    for lineno, line in enumerate(lines, start=1):
        if FENCE_RE.match(line):
            yield lineno, line, True
            in_fence = not in_fence
            continue
        yield lineno, line, in_fence


def empty_sections(
    path: str, lines: list[str], headings: list[tuple[int, int, str]]
) -> list[Finding]:
    """Flag headings with no text and no deeper headings beneath them."""
    findings: list[Finding] = []
    for index, (lineno, level, title) in enumerate(headings):
        if index + 1 < len(headings):
            next_lineno, next_level = headings[index + 1][0], headings[index + 1][1]
        else:
            next_lineno, next_level = len(lines) + 1, 0
        body = lines[lineno:next_lineno - 1]
        has_text = any(row.strip() for row in body)
        if has_text or next_level > level:
            continue
        findings.append(
            Finding(path, lineno, "empty-section", f"section '{title}' has no content")
        )
    return findings


def lint_text(path: str, text: str, options: Options) -> list[Finding]:
    """Lint one document and return findings sorted by line."""
    options.validate()
    lines = text.splitlines()
    findings: list[Finding] = []
    headings: list[tuple[int, int, str]] = []
    first_seen: dict[str, int] = {}

    for lineno, line, fenced in scan(lines):
        if fenced:
            continue
        if len(line) > options.max_line:
            findings.append(
                Finding(path, lineno, "long-line", f"{len(line)} chars, limit {options.max_line}")
            )
        heading = parse_heading(line)
        if heading is None:
            continue
        level, title = heading
        key = normalise(title)
        if key in first_seen:
            findings.append(
                Finding(path, lineno, "duplicate-heading", f"'{title}' repeats line {first_seen[key]}")
            )
        else:
            first_seen[key] = lineno
        headings.append((lineno, level, title))

    findings.extend(empty_sections(path, lines, headings))

    tokens = estimate_tokens(text)
    if tokens > options.max_tokens:
        findings.append(
            Finding(path, 1, "token-budget", f"~{tokens} tokens, budget {options.max_tokens}")
        )

    findings.sort(key=lambda item: (item.line, item.rule))
    return findings


def lint_paths(paths: list[str], options: Options) -> list[Finding]:
    """Lint every path in order, raising FileNotFoundError on read errors."""
    findings: list[Finding] = []
    for raw in paths:
        path = Path(raw)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise FileNotFoundError(f"{raw}: {exc.strerror}") from exc
        findings.extend(lint_text(str(path), text, options))
    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="promptlint", description="Lint markdown prompt files.")
    parser.add_argument("paths", nargs="+", metavar="FILE", help="prompt files to check")
    parser.add_argument("--max-tokens", type=int, default=800, help="token budget per file (default 800)")
    parser.add_argument("--max-line", type=int, default=200, help="maximum line length (default 200)")
    parser.add_argument("--json", action="store_true", help="print findings as a JSON array")
    parser.add_argument("--quiet", action="store_true", help="suppress stdout, keep the exit code")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    options = Options(max_tokens=args.max_tokens, max_line=args.max_line)
    try:
        findings = lint_paths(args.paths, options)
    except (FileNotFoundError, ValueError) as exc:
        print(f"promptlint: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([finding.as_dict() for finding in findings], indent=2))
    elif not args.quiet:
        for finding in findings:
            print(finding.render())
        print(f"{len(findings)} problem(s) in {len(args.paths)} file(s)", file=sys.stderr)

    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
