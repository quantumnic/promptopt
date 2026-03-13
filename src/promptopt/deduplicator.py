"""Detect and remove duplicate/redundant blocks in prompts."""

from __future__ import annotations
import re
from dataclasses import dataclass


@dataclass
class DuplicateBlock:
    first_line: int
    duplicate_line: int
    content: str
    line_count: int
    tokens_approx: int


def _lines_to_chunks(lines: list[str], chunk_size: int) -> dict[str, list[int]]:
    """Map normalized chunk -> list of starting line indices."""
    chunks: dict[str, list[int]] = {}
    for i in range(len(lines) - chunk_size + 1):
        chunk = "\n".join(ln.strip() for ln in lines[i : i + chunk_size] if ln.strip())
        if len(chunk) < 20:
            continue
        chunks.setdefault(chunk, []).append(i)
    return chunks


def find_duplicates(text: str, min_lines: int = 3) -> list[DuplicateBlock]:
    """Find identical blocks of at least min_lines in text."""
    lines = text.splitlines()
    chunks = _lines_to_chunks(lines, min_lines)
    duplicates: list[DuplicateBlock] = []
    seen_ranges: set[tuple[int, int]] = set()

    for chunk, positions in chunks.items():
        if len(positions) < 2:
            continue
        first = positions[0]
        for dup in positions[1:]:
            # Don't report overlapping ranges
            if any(abs(dup - s) < min_lines for s, _ in seen_ranges):
                continue
            seen_ranges.add((dup, dup + min_lines))
            duplicates.append(
                DuplicateBlock(
                    first_line=first + 1,
                    duplicate_line=dup + 1,
                    content=chunk[:120],
                    line_count=min_lines,
                    tokens_approx=max(1, len(chunk.split())),
                )
            )
    return duplicates


def deduplicate(text: str, min_lines: int = 3) -> tuple[str, int]:
    """Remove duplicate blocks. Returns (optimized_text, tokens_saved)."""
    dupes = find_duplicates(text, min_lines)
    if not dupes:
        return text, 0

    lines = text.splitlines()
    remove_ranges: set[int] = set()
    tokens_saved = 0

    for d in dupes:
        start = d.duplicate_line - 1
        end = start + d.line_count
        for i in range(start, min(end, len(lines))):
            remove_ranges.add(i)
        tokens_saved += d.tokens_approx

    result_lines = []
    i = 0
    while i < len(lines):
        if i in remove_ranges:
            # Insert placeholder at first removed line of each block
            if i - 1 not in remove_ranges:
                first = next(d.first_line for d in dupes if d.duplicate_line - 1 == i)
                result_lines.append(f"# [DUPLICATE OF BLOCK AT LINE {first} — OMITTED]")
            # Skip the duplicate line
        else:
            result_lines.append(lines[i])
        i += 1

    return "\n".join(result_lines), tokens_saved


def jaccard_similarity(a: str, b: str) -> float:
    """Compute Jaccard similarity between two text blocks."""
    set_a = set(a.lower().split())
    set_b = set(b.lower().split())
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def find_similar_sections(text: str, threshold: float = 0.85, min_words: int = 20) -> list[tuple[int, int, float]]:
    """Find similar (not identical) sections. Returns list of (line_a, line_b, similarity)."""
    paragraphs = re.split(r"\n{2,}", text)
    results: list[tuple[int, int, float]] = []
    line_counter = 0
    para_lines: list[tuple[int, str]] = []
    for p in paragraphs:
        if len(p.split()) >= min_words:
            para_lines.append((line_counter + 1, p))
        line_counter += p.count("\n") + 2

    for i in range(len(para_lines)):
        for j in range(i + 1, len(para_lines)):
            sim = jaccard_similarity(para_lines[i][1], para_lines[j][1])
            if sim >= threshold:
                results.append((para_lines[i][0], para_lines[j][0], round(sim, 2)))
    return results
