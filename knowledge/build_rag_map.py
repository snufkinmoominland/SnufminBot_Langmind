"""Auto-build Lightweight GraphRAG Map (00-dot-to-dot-map.md) and LangMind RAG bundles.

Uses Python standard library only so it runs cleanly in GitHub Actions or locally
on any Obsidian / GitBook folder (including snufkin-federation_system).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import re
from urllib.parse import unquote

IGNORED_DIRS = {".git", ".obsidian", ".github", "node_modules", "knowledge_rag_bundles"}
IGNORED_FILES = {"00-dot-to-dot-map.md", "SUMMARY.md"}

WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|([^\]]+))?\]\]")
MDLINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
INLINE_TAG_RE = re.compile(r"(?:^|\s)#([a-zA-Z0-9_\-\u0E00-\u0E7F]{2,})")
HEADING_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)


@dataclass
class NoteInfo:
    rel_path: str
    stem: str
    title: str
    category: str
    tags: list[str] = field(default_factory=list)
    outgoing_targets: list[str] = field(default_factory=list)
    body: str = ""


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Parse lightweight YAML frontmatter without external dependencies."""
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    meta: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in lines[1:end_idx]:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key:
            val = stripped[2:].strip().strip("\"'")
            meta.setdefault(current_list_key, [])
            if isinstance(meta[current_list_key], list):
                meta[current_list_key].append(val)
            continue
        current_list_key = None
        if ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        if not val:
            meta[key] = []
            current_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            items = [
                item.strip().strip("\"'")
                for item in val[1:-1].split(",")
                if item.strip()
            ]
            meta[key] = items
        else:
            meta[key] = val.strip("\"'")

    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return meta, body


def extract_title(body: str, fallback: str) -> str:
    match = HEADING_RE.search(body)
    return match.group(1).strip() if match else fallback


def normalize_target(raw_target: str, current_rel: str) -> str:
    cleaned = unquote(raw_target.strip().split("#", 1)[0])
    if cleaned.endswith(".md"):
        cleaned = cleaned[:-3]
    if "/" in cleaned:
        # Resolve relative path like ../02-dfir-and-blue-team/ransomware-dfir-playbook
        parent = Path(current_rel).parent
        resolved = (parent / cleaned).as_posix()
        # Normalize .. segments manually without touching filesystem
        parts: list[str] = []
        for part in resolved.split("/"):
            if part in ("", "."):
                continue
            if part == ".." and parts:
                parts.pop()
            elif part != "..":
                parts.append(part)
        return Path("/".join(parts)).stem.lower()
    return Path(cleaned).stem.lower()


def collect_notes(root: Path) -> list[NoteInfo]:
    notes: list[NoteInfo] = []
    for path in sorted(root.rglob("*.md")):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if path.name in IGNORED_FILES:
            continue
        rel = path.relative_to(root).as_posix()
        if rel == "README.md":
            continue
        raw = path.read_text(encoding="utf-8", errors="ignore")
        meta, body = parse_frontmatter(raw)

        default_cat = path.relative_to(root).parts[0] if len(path.relative_to(root).parts) > 1 else "general"
        category = str(meta.get("category") or default_cat)

        tags: list[str] = []
        raw_tags = meta.get("tags", [])
        if isinstance(raw_tags, list):
            tags.extend(str(t).lstrip("#").strip() for t in raw_tags if str(t).strip())
        elif isinstance(raw_tags, str) and raw_tags:
            tags.append(raw_tags.lstrip("#").strip())

        for m in INLINE_TAG_RE.finditer(body):
            tag = m.group(1).strip()
            if tag not in tags:
                tags.append(tag)

        targets: list[str] = []
        raw_related = meta.get("related", [])
        related_text = " ".join(str(x) for x in raw_related) if isinstance(raw_related, list) else str(raw_related)
        for source_text in (related_text, body):
            for wm in WIKILINK_RE.finditer(source_text):
                t = normalize_target(wm.group(1), rel)
                if t and t != path.stem.lower() and t not in targets:
                    targets.append(t)
            for ml in MDLINK_RE.finditer(source_text):
                href = ml.group(2).strip()
                if href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                t = normalize_target(href, rel)
                if t and t != path.stem.lower() and t != "readme" and t not in targets:
                    targets.append(t)

        title = extract_title(body, path.stem)
        notes.append(
            NoteInfo(
                rel_path=rel,
                stem=path.stem.lower(),
                title=title,
                category=category,
                tags=sorted(set(tags)),
                outgoing_targets=targets,
                body=body,
            )
        )
    return notes


def render_dot_to_dot_map(notes: list[NoteInfo]) -> str:
    by_stem = {n.stem: n for n in notes if Path(n.rel_path).name != "README.md"}
    by_cat: dict[str, list[NoteInfo]] = defaultdict(list)
    by_tag: dict[str, list[NoteInfo]] = defaultdict(list)
    backlinks: dict[str, set[str]] = defaultdict(set)

    for note in notes:
        if Path(note.rel_path).name == "README.md":
            continue
        by_cat[note.category].append(note)
        for tag in note.tags:
            by_tag[tag].append(note)
        for target in note.outgoing_targets:
            if target in by_stem and target != note.stem:
                backlinks[target].add(note.stem)

    lines: list[str] = [
        "# แผนที่ความเชื่อมโยง Dot-to-Dot (Auto-Generated Graph)",
        "",
        "> ไฟล์นี้ถูกสร้างอัตโนมัติจาก Frontmatter (`category`, `tags`, `related`) และลิงก์ในเอกสาร เพื่อจำลอง **Lightweight GraphRAG** สำหรับ GitBook และ LangMind RAG (ไม่ต้องอัปเดตด้วยมือ)",
        "",
        "## 1. โครงสร้างองค์ความรู้ตามหมวดหมู่ (Category Index)",
        "",
    ]

    for cat in sorted(by_cat):
        lines.append(f"### หมวด `{cat}`")
        for note in sorted(by_cat[cat], key=lambda x: x.rel_path):
            tag_str = ", ".join(f"`#{t}`" for t in note.tags) if note.tags else "-"
            lines.append(f"- [{note.title}]({note.rel_path}) — Tags: {tag_str}")
        lines.append("")

    lines.extend(
        [
            "## 2. กราฟความเชื่อมโยงตามหัวข้อ (Tag Relationship Graph)",
            "",
            "| หัวข้อ / Tag | เอกสารที่เชื่อมโยงถึงกัน |",
            "| :--- | :--- |",
        ]
    )
    for tag in sorted(by_tag):
        linked = by_tag[tag]
        if len(linked) < 2:
            continue
        doc_links = " ↔ ".join(
            f"[{n.title}]({n.rel_path})" for n in sorted(linked, key=lambda x: x.rel_path)
        )
        lines.append(f"| `#{tag}` | {doc_links} |")

    lines.extend(
        [
            "",
            "## 3. เส้นทางเชื่อมโยงระหว่างเอกสาร (Cross-Links & Backlinks)",
            "",
        ]
    )
    for note in sorted(by_stem.values(), key=lambda x: x.rel_path):
        out_notes = [by_stem[t] for t in note.outgoing_targets if t in by_stem]
        in_notes = [by_stem[s] for s in sorted(backlinks.get(note.stem, set())) if s in by_stem]
        if not out_notes and not in_notes:
            continue
        lines.append(f"### {note.title}")
        if out_notes:
            out_str = ", ".join(f"[{o.title}]({o.rel_path})" for o in out_notes)
            lines.append(f"- **เชื่อมโยงไป (Outbound):** {out_str}")
        if in_notes:
            in_str = ", ".join(f"[{i.title}]({i.rel_path})" for i in in_notes)
            lines.append(f"- **ถูกอ้างอิงจาก (Backlinks):** {in_str}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def clean_for_rag(body: str) -> str:
    """Convert Obsidian Wikilinks into plain readable titles for clean RAG chunks."""
    def replace_wiki(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        alias = match.group(2).strip() if match.group(2) else target
        return alias

    return WIKILINK_RE.sub(replace_wiki, body).strip()


def export_rag_bundles(notes: list[NoteInfo], map_markdown: str, bundle_dir: Path) -> list[Path]:
    bundle_dir.mkdir(parents=True, exist_ok=True)
    for old_file in bundle_dir.glob("*.md"):
        old_file.unlink()

    written: list[Path] = []
    map_bundle = bundle_dir / "00-dot-to-dot-map.md"
    map_bundle.write_text(map_markdown, encoding="utf-8")
    written.append(map_bundle)

    by_folder: dict[str, list[NoteInfo]] = defaultdict(list)
    for note in notes:
        if Path(note.rel_path).name == "README.md":
            continue
        if "template-" in Path(note.rel_path).name:
            continue
        folder = Path(note.rel_path).parts[0] if len(Path(note.rel_path).parts) > 1 else "general"
        by_folder[folder].append(note)

    for folder, folder_notes in sorted(by_folder.items()):
        parts: list[str] = [
            f"# RAG Bundle: {folder}",
            "",
            "> รวมเอกสารหมวดเดียวกันแบบ Self-Contained พร้อม Metadata สำหรับ LangMind RAG",
            "",
        ]
        for note in sorted(folder_notes, key=lambda x: x.rel_path):
            tags_str = ", ".join(note.tags) if note.tags else "-"
            related_str = ", ".join(note.outgoing_targets) if note.outgoing_targets else "-"
            parts.append("---")
            parts.append(
                f"[บริบทเอกสาร | หมวด: {note.category} | ไฟล์: {note.rel_path} | Tags: {tags_str} | โยงถึง: {related_str}]"
            )
            parts.append("")
            parts.append(clean_for_rag(note.body))
            parts.append("")
        out_path = bundle_dir / f"{folder}.md"
        out_path.write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
        written.append(out_path)

    return written


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate Lightweight GraphRAG Map and clean LangMind RAG bundles."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Root directory of Markdown knowledge base (defaults to knowledge/).",
    )
    parser.add_argument(
        "--bundle-dir",
        type=Path,
        default=None,
        help="Output directory for category RAG bundles (defaults to <root>/../knowledge_rag_bundles).",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    bundle_dir = (
        args.bundle_dir.resolve()
        if args.bundle_dir
        else (root.parent / "knowledge_rag_bundles").resolve()
    )

    notes = collect_notes(root)
    map_md = render_dot_to_dot_map(notes)
    map_path = root / "00-dot-to-dot-map.md"
    map_path.write_text(map_md, encoding="utf-8")

    bundles = export_rag_bundles(notes, map_md, bundle_dir)
    print(f"Scanned {len(notes)} notes in {root}")
    print(f"Generated Graph Map: {map_path}")
    print(f"Exported {len(bundles)} RAG bundles to {bundle_dir}:")
    for b in bundles:
        print(f"  - {b.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
