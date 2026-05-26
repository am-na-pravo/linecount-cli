"""Line counting helpers for source files."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

COMMENT_PREFIXES = {
    ".py": ("#",),
    ".sh": ("#",),
    ".bash": ("#",),
    ".js": ("//", "/*", "*"),
    ".ts": ("//", "/*", "*"),
    ".go": ("//",),
    ".rs": ("//",),
    ".c": ("//", "/*", "*"),
    ".h": ("//", "/*", "*"),
}


@dataclass(frozen=True)
class FileCounts:
    path: str
    code: int
    comment: int
    blank: int

    @property
    def total(self) -> int:
        return self.code + self.comment + self.blank


def normalize_extensions(values: Iterable[str]) -> tuple[str, ...]:
    result: list[str] = []
    for value in values:
        for item in value.split(","):
            cleaned = item.strip().lower()
            if not cleaned:
                continue
            if not cleaned.startswith("."):
                cleaned = "." + cleaned
            if cleaned not in result:
                result.append(cleaned)
    return tuple(result)


def iter_source_files(root: Path, extensions: Sequence[str]) -> list[Path]:
    allowed = set(extensions)
    if root.is_file():
        return [root] if root.suffix.lower() in allowed else []
    if not root.exists():
        return []
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in allowed and ".git" not in path.parts
    )


def _is_comment(stripped: str, prefixes: Sequence[str]) -> bool:
    return any(stripped.startswith(prefix) for prefix in prefixes)


def count_file(path: Path) -> FileCounts:
    prefixes = COMMENT_PREFIXES.get(path.suffix.lower(), ("#", "//"))
    code = comment = blank = 0
    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            blank += 1
        elif _is_comment(stripped, prefixes):
            comment += 1
        else:
            code += 1
    return FileCounts(str(path), code, comment, blank)


def count_path(root: Path, extensions: Sequence[str]) -> list[FileCounts]:
    return [count_file(path) for path in iter_source_files(root, extensions)]


def totals(counts: Iterable[FileCounts]) -> dict[str, int]:
    code = comment = blank = 0
    for item in counts:
        code += item.code
        comment += item.comment
        blank += item.blank
    return {"code": code, "comment": comment, "blank": blank, "total": code + comment + blank}
