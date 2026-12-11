import zipfile
from pathlib import Path
from typing import List

from lxml import etree


class EvaluationError(Exception):
    """Raised when a document cannot be read."""


# --------------------------------------------------------------------------- #
# Document reading (text only; images are not processed)
# --------------------------------------------------------------------------- #
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
# images, drawings and text boxes are skipped
_SKIP_TAGS = {
    _W + "drawing",
    _W + "pict",
    _W + "object",
    "{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent",
}


def _paragraph_text(p) -> str:
    """Text of one paragraph, including text inside hyperlinks/content controls (citations)."""
    parts: List[str] = []

    def walk(el):
        for ch in el:
            tag = ch.tag
            if tag in _SKIP_TAGS:
                continue
            if tag == _W + "t":
                parts.append(ch.text or "")
            elif tag in (_W + "tab", _W + "br", _W + "cr"):
                parts.append(" ")
            else:
                walk(ch)

    walk(p)
    return "".join(parts).strip()


def _table_lines(tbl) -> List[str]:
    """One DOCX table as a Markdown table."""
    lines: List[str] = [""]
    header_done = False
    for tr in tbl.findall(_W + "tr"):
        cells = []
        for tc in tr.findall(_W + "tc"):
            texts = [_paragraph_text(p) for p in tc.iter(_W + "p")]
            cells.append(" ".join(t for t in texts if t).replace("|", "/"))
        if not any(cells):
            continue
        lines.append("| " + " | ".join(cells) + " |")
        if not header_done:
            lines.append("|" + " --- |" * len(cells))
            header_done = True
    lines.append("")
    return lines


def _collect_blocks(parent, lines: List[str]) -> None:
    for ch in parent:
        tag = ch.tag
        if tag == _W + "p":
            text = _paragraph_text(ch)
            if text:
                lines.append(text)
        elif tag == _W + "tbl":
            lines.extend(_table_lines(ch))
        elif tag == _W + "sdt":  # block-level content control
            content = ch.find(_W + "sdtContent")
            if content is not None:
                _collect_blocks(content, lines)


def _docx_to_text(upload_path: Path) -> str:
    try:
        with zipfile.ZipFile(upload_path) as zf:
            xml = zf.read("word/document.xml")  # only the text part; images are never read
    except (zipfile.BadZipFile, KeyError) as exc:
        raise EvaluationError(
            "The Word file is damaged and could not be read. "
            "Please open it in Word, save it again as .docx, and upload it again."
        ) from exc
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    body = etree.fromstring(xml, parser).find(_W + "body")
    lines: List[str] = []
    _collect_blocks(body, lines)
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Test runner: read every .docx in the knowledge base and print the result
# --------------------------------------------------------------------------- #
KNOWLEDGE_BASE_DIR = Path(__file__).resolve().parent / "company_knowledge_base"
PREVIEW_CHARS = 1500  # how much text to print per file; set to None to print everything


def main() -> None:
    if not KNOWLEDGE_BASE_DIR.exists():
        print(f"[ERROR] Folder not found: {KNOWLEDGE_BASE_DIR}")
        print("Put this script in the same folder that contains 'company_knowledge_base'.")
        return

    # skip Word temp files like ~$something.docx
    docx_files = sorted(
        p for p in KNOWLEDGE_BASE_DIR.rglob("*.docx") if not p.name.startswith("~$")
    )
    print(f"Knowledge base : {KNOWLEDGE_BASE_DIR}")
    print(f"DOCX files found: {len(docx_files)}\n")

    ok, failed = 0, 0
    for path in docx_files:
        rel = path.relative_to(KNOWLEDGE_BASE_DIR)
        print("=" * 90)
        print(f"FILE   : {rel}")
        try:
            text = _docx_to_text(path)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"STATUS : FAILED -> {exc}")
            continue

        ok += 1
        print(f"STATUS : OK  |  characters: {len(text)}  |  lines: {len(text.splitlines())}")
        print("-" * 90)
        if PREVIEW_CHARS is None or len(text) <= PREVIEW_CHARS:
            print(text)
        else:
            print(text[:PREVIEW_CHARS])
            print(f"\n... [truncated, {len(text) - PREVIEW_CHARS} more characters] ...")
        print()

    print("=" * 90)
    print(f"SUMMARY: {ok} read OK, {failed} failed, {len(docx_files)} total")


if __name__ == "__main__":
    main()