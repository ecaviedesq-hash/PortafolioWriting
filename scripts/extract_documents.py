#!/usr/bin/env python3
"""Extract Esteban's portfolio documents verbatim.

Reading views keep the wording of each .docx exactly. This script copies the
original files, pulls embedded images, and writes HTML that escapes text
instead of rewriting it. Run:

    python3 scripts/extract_documents.py "/path/to/Caviedes_Final_Portfolio Final"
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

from lxml import etree

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - optional polish
    PdfReader = None

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = {"w": W, "r": R, "wp": WP, "a": A}

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
DOCS_DIR = PUBLIC / "documents"
MEDIA_DIR = PUBLIC / "media"
READING_DIR = PUBLIC / "reading"
DATA_DIR = ROOT / "src" / "data"

SANS = {
    "Arial",
    "Calibri",
    "Carlito",
    "Liberation Sans",
    "Helvetica",
    "Aptos",
}
SERIF = {
    "Times New Roman",
    "Times",
    "Liberation Serif",
    "Georgia",
    "Cambria",
    "Palatino",
}

IMAGE_ALTS = {
    ("whats-so-funny", "image1.png"): (
        "Cover of the magazine Salud Dominical, Año 3 No. 135, 15 de marzo de 2020. "
        "A person wears an orange full-face gas mask. Headlines in Spanish treat the "
        "pandemic as entertainment, including music, hygiene, and sex."
    ),
    ("whats-so-funny-prewriting", "image1.png"): (
        "Cover of the magazine Salud Dominical, Año 3 No. 135, 15 de marzo de 2020. "
        "A person wears an orange full-face gas mask. Headlines in Spanish treat the "
        "pandemic as entertainment, including music, hygiene, and sex."
    ),
    ("rhetorical-analysis", "image1.jpeg"): (
        "Circular diagram titled Elements of Thought, divided into purpose, question at issue, "
        "information, interpretation and inference, concepts, assumptions, implications and "
        "consequences, and point of view."
    ),
    ("rhetorical-analysis", "image2.jpeg"): (
        "Page 7 of the Miniature Guide to Analytic Thinking. It lists the standards clarity, "
        "accuracy, precision, relevance, depth, breadth, logic, significance, and fairness, "
        "each with questions. Footer: © 2005 Foundation for Critical Thinking, "
        "www.criticalthinking.org."
    ),
}


def local(tag: str) -> str:
    return tag.split("}")[-1] if tag.startswith("{") else tag


def attr(el: etree._Element, name: str) -> str | None:
    return el.get(f"{{{W}}}{name}")


def font_css(name: str | None) -> str | None:
    if not name:
        return None
    if name in SERIF:
        return None
    if name in SANS:
        return "'Source Sans 3', Calibri, Arial, sans-serif"
    safe = name.replace("\\", "").replace("'", "")
    return f"'{safe}', sans-serif"


class RunProps:
    def __init__(self) -> None:
        self.bold = False
        self.italic = False
        self.underline = False
        self.size: float | None = None
        self.font: str | None = None

    def key(self) -> tuple:
        return (self.bold, self.italic, self.underline, self.size, self.font)


def read_run_props(rPr: etree._Element | None) -> RunProps:
    props = RunProps()
    if rPr is None:
        return props
    for child in rPr:
        name = local(child.tag)
        val = attr(child, "val")
        if name in {"b", "bCs"} and val not in {"0", "false", "off"}:
            props.bold = True
        elif name in {"i", "iCs"} and val not in {"0", "false", "off"}:
            props.italic = True
        elif name == "u" and val not in {None, "none", "0", "false"}:
            props.underline = True
        elif name == "sz" and val and val.isdigit():
            props.size = int(val) / 2
        elif name == "rFonts":
            props.font = (
                child.get(f"{{{W}}}ascii")
                or child.get(f"{{{W}}}hAnsi")
                or child.get(f"{{{W}}}cs")
            )
    return props


def line_height(line: str | None, default: str) -> str:
    mapping = {
        "480": "2",
        "360": "1.7",
        "276": "1.5",
        "240": "1.45",
    }
    if line in mapping:
        return mapping[line]
    return default


def load_numbering(z: zipfile.ZipFile) -> dict[str, int]:
    """Map numId to the starting decimal value at ilvl 0."""
    if "word/numbering.xml" not in z.namelist():
        return {}
    root = etree.fromstring(z.read("word/numbering.xml"))
    abstracts: dict[str, int] = {}
    for abstract in root.findall("w:abstractNum", NS):
        aid = abstract.get(f"{{{W}}}abstractNumId")
        start = 1
        for lvl in abstract.findall("w:lvl", NS):
            if lvl.get(f"{{{W}}}ilvl") != "0":
                continue
            fmt = lvl.find("w:numFmt", NS)
            text = lvl.find("w:lvlText", NS)
            start_el = lvl.find("w:start", NS)
            if fmt is not None and attr(fmt, "val") not in {None, "decimal"}:
                start = 0
                break
            if text is not None and attr(text, "val") not in {None, "%1."}:
                start = 0
                break
            if start_el is not None and attr(start_el, "val"):
                start = int(attr(start_el, "val") or "1")
        if aid is not None:
            abstracts[aid] = start
    nums: dict[str, int] = {}
    for num in root.findall("w:num", NS):
        nid = num.get(f"{{{W}}}numId")
        abs_el = num.find("w:abstractNumId", NS)
        if nid and abs_el is not None:
            nums[nid] = abstracts.get(attr(abs_el, "val") or "", 1)
    return nums


def rel_targets(z: zipfile.ZipFile) -> dict[str, str]:
    rels = etree.fromstring(z.read("word/_rels/document.xml.rels"))
    out: dict[str, str] = {}
    for rel in rels:
        rid = rel.get("Id")
        target = rel.get("Target")
        if rid and target:
            out[rid] = target
    return out


def paragraph_text(p: etree._Element) -> str:
    chunks: list[str] = []
    for node in p.iter():
        name = local(node.tag)
        if name == "t" and node.text:
            parent_names = [local(a.tag) for a in node.iterancestors()]
            if "del" in parent_names:
                continue
            chunks.append(node.text)
        elif name == "tab":
            chunks.append("\t")
        elif name in {"br", "cr"}:
            chunks.append("\n")
    return "".join(chunks)


def paragraph_images(p: etree._Element) -> list[tuple[str, str, str | None]]:
    images: list[tuple[str, str, str | None]] = []
    for drawing in p.iter():
        if local(drawing.tag) != "drawing":
            continue
        blip = None
        for node in drawing.iter():
            if local(node.tag) == "blip":
                blip = node
                break
        if blip is None:
            continue
        rid = blip.get(f"{{{R}}}embed")
        descr = ""
        width_in = None
        for node in drawing.iter():
            if local(node.tag) == "docPr":
                descr = node.get("descr") or ""
            if local(node.tag) == "extent" and node.get("cx") and width_in is None:
                # Prefer the wordprocessing drawing extent (first one).
                try:
                    width_in = int(node.get("cx") or "0") / 914400
                except ValueError:
                    width_in = None
        if rid:
            images.append((rid, descr, f"{width_in:.3f}" if width_in else None))
    return images


def render_runs(p: etree._Element, default_size: float) -> str:
    parts: list[str] = []
    buffer = ""
    current: tuple | None = None

    def flush() -> None:
        nonlocal buffer, current
        if buffer == "":
            current = None
            return
        parts.append(wrap(buffer, current, default_size))
        buffer = ""
        current = None

    def push(text: str, props: RunProps) -> None:
        nonlocal buffer, current
        key = props.key()
        if current == key:
            buffer += text
            return
        flush()
        buffer = text
        current = key

    def walk(el: etree._Element, inherited: RunProps | None = None) -> None:
        name = local(el.tag)
        if name == "del":
            return
        if name == "r":
            props = read_run_props(el.find("w:rPr", NS))
            for child in el:
                child_name = local(child.tag)
                if child_name == "t" and child.text:
                    push(child.text, props)
                elif child_name == "tab":
                    push("\t", props)
                elif child_name in {"br", "cr"}:
                    push("\n", props)
                elif child_name == "drawing":
                    flush()
                    # Images are rendered by the paragraph walker so they are
                    # not duplicated when a drawing sits inside a run.
            return
        for child in el:
            walk(child, inherited)

    # Text only. Images are separate so a drawing inside a run is not emitted twice.
    for child in p:
        if local(child.tag) in {"r", "hyperlink", "ins", "smartTag"}:
            walk(child)
    flush()
    return "".join(parts)


def wrap(text: str, key: tuple | None, default_size: float) -> str:
    if key is None:
        return html.escape(text)
    bold, italic, underline, size, font = key
    inner = html.escape(text, quote=False)
    styles: list[str] = []
    css = font_css(font)
    if css:
        styles.append(f"font-family:{css}")
    if size and abs(size - default_size) >= 0.4:
        styles.append(f"font-size:{(size / default_size):.4f}em")
    if styles:
        inner = f'<span style="{";".join(styles)}">{inner}</span>'
    if underline:
        inner = f"<u>{inner}</u>"
    if italic:
        inner = f"<em>{inner}</em>"
    if bold:
        inner = f"<strong>{inner}</strong>"
    return inner


def style_line_default(z: zipfile.ZipFile) -> tuple[str, float]:
    """Return (css line-height, default font size pt) from Normal."""
    line = "240"
    size = 12.0
    if "word/styles.xml" not in z.namelist():
        return line_height(line, "1.6"), size
    root = etree.fromstring(z.read("word/styles.xml"))
    for style in root.findall("w:style", NS):
        if style.get(f"{{{W}}}styleId") not in {"Normal", "normal"}:
            continue
        spacing = style.find("w:pPr/w:spacing", NS)
        if spacing is not None and attr(spacing, "line"):
            line = attr(spacing, "line") or line
        sz = style.find("w:rPr/w:sz", NS)
        if sz is not None and attr(sz, "val") and str(attr(sz, "val")).isdigit():
            size = int(attr(sz, "val") or "24") / 2
    return line_height(line, "1.6"), size


def part_paragraphs(xml: bytes) -> list[str]:
    root = etree.fromstring(xml)
    texts = []
    for p in root.findall(".//w:p", NS):
        text = paragraph_text(p)
        if text.strip():
            texts.append(text)
    return texts


def extract_docx(src: Path, doc_id: str, variant: str) -> dict:
    paragraphs: list[str] = []
    footnotes: list[str] = []
    with zipfile.ZipFile(src) as z:
        default_lh, default_size = style_line_default(z)
        numbering = load_numbering(z)
        counters: dict[str, int] = {}
        rels = rel_targets(z)
        root = etree.fromstring(z.read("word/document.xml"))
        body = root.find("w:body", NS)
        html_parts: list[str] = []
        assert body is not None
        pending_blank = False
        seen_content = False
        for p in body.findall("w:p", NS):
            text = paragraph_text(p)
            images = paragraph_images(p)
            if text.strip():
                paragraphs.append(text)
            if not text.strip() and not images:
                if seen_content:
                    pending_blank = True
                continue
            if pending_blank:
                html_parts.append('<div class="doc-break"></div>')
                pending_blank = False
            seen_content = True
            pPr = p.find("w:pPr", NS)
            classes = ["doc-p"]
            styles: list[str] = []
            list_marker = ""
            align = None
            line = None
            before = after = None
            first = None
            if pPr is not None:
                jc = pPr.find("w:jc", NS)
                if jc is not None and attr(jc, "val"):
                    align = attr(jc, "val")
                spacing = pPr.find("w:spacing", NS)
                if spacing is not None:
                    line = attr(spacing, "line")
                    before = attr(spacing, "before")
                    after = attr(spacing, "after")
                ind = pPr.find("w:ind", NS)
                if ind is not None:
                    first = attr(ind, "firstLine")
                num = pPr.find("w:numPr", NS)
                if num is not None:
                    num_id_el = num.find("w:numId", NS)
                    ilvl_el = num.find("w:ilvl", NS)
                    num_id = attr(num_id_el, "val") if num_id_el is not None else None
                    ilvl = attr(ilvl_el, "val") if ilvl_el is not None else "0"
                    if num_id and ilvl == "0" and numbering.get(num_id, 0) > 0:
                        counters[num_id] = counters.get(num_id, numbering[num_id] - 1) + 1
                        list_marker = f"{counters[num_id]}."
                        classes.append("list-item")
            if align in {"center", "right", "both"}:
                classes.append(f"align-{align}")
            if first and first not in {"0", "auto"}:
                classes.append("indent")
            lh = line_height(line, default_lh)
            styles.append(f"line-height:{lh}")
            if before and before.isdigit() and int(before) > 0:
                styles.append(f"margin-top:{int(before) / 20:.2f}pt")
            if after and after.isdigit() and int(after) > 0:
                styles.append(f"margin-bottom:{int(after) / 20:.2f}pt")
            if images and not text.strip():
                for rid, descr, width in images:
                    html_parts.append(image_html(z, rels, rid, descr, width, doc_id))
                continue
            inner = render_runs(p, default_size)
            if list_marker:
                inner = f'<span class="list-marker">{list_marker}</span>{inner}'
            style_attr = f' style="{";".join(styles)}"' if styles else ""
            html_parts.append(f'<p class="{" ".join(classes)}"{style_attr}>{inner}</p>')
            for rid, descr, width in images:
                html_parts.append(image_html(z, rels, rid, descr, width, doc_id))

        for name in sorted(n for n in z.namelist() if re.fullmatch(r"word/footer\d+\.xml", n)):
            for note in part_paragraphs(z.read(name)):
                if note.strip().isdigit():
                    continue
                if note not in footnotes:
                    footnotes.append(note)
        if footnotes:
            notes = "".join(f"<p>{html.escape(note, quote=False)}</p>" for note in footnotes)
            html_parts.append(f'<footer class="doc-footnote">{notes}</footer>')

    reading = "\n".join(html_parts) + "\n"
    return {
        "html": reading,
        "paragraphs": paragraphs,
        "footnotes": footnotes,
        "variant": variant,
        "lineHeight": default_lh,
    }


def image_html(
    z: zipfile.ZipFile,
    rels: dict[str, str],
    rid: str,
    descr: str,
    width: str | None,
    doc_id: str,
) -> str:
    target = rels.get(rid, "")
    filename = Path(target).name
    source = "word/" + target.lstrip("./") if not target.startswith("word/") else target
    if source not in z.namelist():
        # Targets look like "media/image1.png".
        source = "word/" + target.replace("\\", "/").lstrip("./")
    data = z.read(source)
    dest_dir = MEDIA_DIR / doc_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / filename).write_bytes(data)
    curated = IMAGE_ALTS.get((doc_id, filename))
    described = descr.strip() if descr else ""
    alt = curated or described or "Image embedded in the original document"
    src = f"__ASSET__media/{doc_id}/{filename}"
    # Width from the Word drawing is kept as a data attribute for reference.
    # The reading view sizes the figure in CSS so text inside the image stays legible.
    width_attr = f' data-word-width="{html.escape(width)}"' if width else ""
    return (
        f'<figure class="doc-figure"><img src="{src}" alt="{html.escape(alt)}" '
        f'loading="eager" decoding="async"{width_attr} /></figure>'
    )


SECTIONS = [
    {
        "number": 1,
        "slug": "cover-page",
        "title": "Cover Page",
        "shortTitle": "Cover Page",
        "submit": "Name, course, section, instructor, date",
        "documents": [
            {
                "id": "cover-page",
                "label": "Cover page",
                "source": "Caviedes_Cover Page.docx",
                "file": "cover-page.docx",
                "kind": "docx",
                "variant": "cover",
            }
        ],
    },
    {
        "number": 2,
        "slug": "personal-literacy-narrative",
        "title": "Personal Literacy Narrative (Revised)",
        "shortTitle": "Personal Literacy Narrative",
        "submit": "Final revised essay + prewriting evidence + revision memo",
        "documents": [
            {
                "id": "personal-literacy-narrative-revision",
                "label": "Revision",
                "source": "Caviedes_Personal Literacy Narrative_Revision.docx",
                "file": "personal-literacy-narrative-revision.docx",
                "kind": "docx",
                "variant": "essay",
            },
            {
                "id": "personal-literacy-narrative-prewriting",
                "label": "Prewriting",
                "source": "Caviedes_Personal Literacy Narrative_Prewriting.pdf",
                "file": "personal-literacy-narrative-prewriting.pdf",
                "kind": "pdf",
                "variant": "pdf",
            },
        ],
    },
    {
        "number": 3,
        "slug": "literacy-in-career-interview",
        "title": "Literacy in Career Interview (Revised)",
        "shortTitle": "Literacy in Career Interview",
        "submit": "Summary of takeaways + interview evidence + revision memo",
        "documents": [
            {
                "id": "literacy-in-career-interview-prewriting",
                "label": "Prewriting",
                "source": "Caviedes_Literacy in Career Interview_Prewriting.docx",
                "file": "literacy-in-career-interview-prewriting.docx",
                "kind": "docx",
                "variant": "essay",
            }
        ],
    },
    {
        "number": 4,
        "slug": "should-i",
        "title": 'Student-Choice Essay #1: “Should I?” (Revised)',
        "shortTitle": "Should I?",
        "submit": "Final revised essay + prewriting evidence + revision memo",
        "documents": [
            {
                "id": "should-i-revision",
                "label": "Revision",
                "source": "Caviedes_Should I_Revision.docx",
                "file": "should-i-revision.docx",
                "kind": "docx",
                "variant": "essay",
            },
            {
                "id": "should-i-prewriting",
                "label": "Prewriting",
                "source": "Caviedes_Should I_Prewriting.pdf",
                "file": "should-i-prewriting.pdf",
                "kind": "pdf",
                "variant": "pdf",
            },
        ],
    },
    {
        "number": 5,
        "slug": "whats-so-funny",
        "title": 'Student-Choice Essay #2: “What’s So Funny?” (Revised)',
        "shortTitle": "What’s So Funny?",
        "submit": "Final revised essay + prewriting evidence + revision memo",
        "documents": [
            {
                "id": "whats-so-funny",
                "label": "Revision",
                "source": "Caviedes_Whats So Funny.docx",
                "file": "whats-so-funny.docx",
                "kind": "docx",
                "variant": "essay",
            },
            {
                "id": "whats-so-funny-prewriting",
                "label": "Prewriting",
                "source": "Caviedes_Whats So Funny_Prewriting.docx",
                "file": "whats-so-funny-prewriting.docx",
                "kind": "docx",
                "variant": "essay",
            },
        ],
    },
    {
        "number": 6,
        "slug": "service-learning-reflection",
        "title": "Service-Learning Reflection (Revised)",
        "shortTitle": "Service-Learning Reflection",
        "submit": "Final reflection",
        "documents": [
            {
                "id": "service-learning-reflection",
                "label": "Revision",
                "source": "Caviedes_Service-Learning Reflection_Revision.docx",
                "file": "service-learning-reflection-revision.docx",
                "kind": "docx",
                "variant": "essay",
            }
        ],
    },
    {
        "number": 7,
        "slug": "rhetorical-analysis",
        "title": "Rhetorical Analysis",
        "shortTitle": "Rhetorical Analysis",
        "submit": "“Logic of an Article” + prewriting evidence + final draft",
        "documents": [
            {
                "id": "rhetorical-analysis",
                "label": "Analysis",
                "source": "Caviedes_Rhetorical Analysis_.docx",
                "file": "rhetorical-analysis.docx",
                "kind": "docx",
                "variant": "worksheet",
            }
        ],
    },
    {
        "number": 8,
        "slug": "who-are-you-now",
        "title": "Reflective Essay: “Who Are You Now (as a Writer)?”",
        "shortTitle": "Who Are You Now?",
        "submit": "Final revised essay + prewriting",
        "documents": [
            {
                "id": "who-are-you-now-revision",
                "label": "Revision",
                "source": "Caviedes_Who Are You Now_Revision.docx",
                "file": "who-are-you-now-revision.docx",
                "kind": "docx",
                "variant": "essay",
            },
            {
                "id": "who-are-you-now-prewriting",
                "label": "Prewriting",
                "source": "Caviedes_Who Are You Now_Prewriting.docx",
                "file": "who-are-you-now-prewriting.docx",
                "kind": "docx",
                "variant": "essay",
            },
        ],
    },
]


def pdf_pages(path: Path) -> int | None:
    if PdfReader is None:
        return None
    try:
        return len(PdfReader(str(path)).pages)
    except Exception:
        return None


def visible_text(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", "", fragment)
    return html.unescape(text)


def assert_verbatim(fragment: str, paragraphs: list[str], footnotes: list[str], doc_id: str) -> None:
    visible = visible_text(fragment)
    cursor = 0
    for paragraph in paragraphs:
        idx = visible.find(paragraph, cursor)
        if idx < 0:
            raise SystemExit(
                f"{doc_id}: paragraph missing from reading view:\n{paragraph[:240]!r}"
            )
        cursor = idx + len(paragraph)
    for note in footnotes:
        if note not in visible:
            raise SystemExit(f"{doc_id}: footer missing from reading view:\n{note!r}")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: extract_documents.py SOURCE_DIR")
    source = Path(sys.argv[1])
    if not source.is_dir():
        raise SystemExit(f"Source directory not found: {source}")

    if DOCS_DIR.exists():
        shutil.rmtree(DOCS_DIR)
    if MEDIA_DIR.exists():
        shutil.rmtree(MEDIA_DIR)
    if READING_DIR.exists():
        shutil.rmtree(READING_DIR)
    DOCS_DIR.mkdir(parents=True)
    MEDIA_DIR.mkdir(parents=True)
    READING_DIR.mkdir(parents=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    manifest_sections = []
    plaintext = []
    file_count = 0

    for section in SECTIONS:
        documents = []
        for doc in section["documents"]:
            src = source / doc["source"]
            if not src.is_file():
                raise SystemExit(f"Missing source file: {src}")
            dest = DOCS_DIR / doc["file"]
            shutil.copy2(src, dest)
            file_count += 1
            digest = hashlib.sha256(dest.read_bytes()).hexdigest()
            entry = {
                "id": doc["id"],
                "label": doc["label"],
                "originalName": doc["source"],
                "file": f"documents/{doc['file']}",
                "kind": doc["kind"],
                "bytes": dest.stat().st_size,
                "sha256": digest,
                "reading": None,
                "pages": None,
            }
            record = {
                "id": doc["id"],
                "originalName": doc["source"],
                "sha256": digest,
                "paragraphs": [],
                "footnotes": [],
            }
            if doc["kind"] == "docx":
                extracted = extract_docx(src, doc["id"], doc["variant"])
                assert_verbatim(
                    extracted["html"],
                    extracted["paragraphs"],
                    extracted["footnotes"],
                    doc["id"],
                )
                reading_name = f"{doc['id']}.html"
                (READING_DIR / reading_name).write_text(extracted["html"], encoding="utf-8")
                entry["reading"] = f"reading/{reading_name}"
                entry["variant"] = extracted["variant"]
                record["paragraphs"] = extracted["paragraphs"]
                record["footnotes"] = extracted["footnotes"]
            else:
                entry["pages"] = pdf_pages(dest)
                entry["variant"] = "pdf"
            documents.append(entry)
            plaintext.append(record)
        manifest_sections.append(
            {
                "number": section["number"],
                "slug": section["slug"],
                "title": section["title"],
                "shortTitle": section["shortTitle"],
                "submit": section["submit"],
                "documents": documents,
            }
        )

    if file_count != 12:
        raise SystemExit(f"Expected 12 original files, copied {file_count}")
    slugs = [section["slug"] for section in manifest_sections]
    if slugs[-1] != "who-are-you-now" or [s["number"] for s in manifest_sections] != list(range(1, 9)):
        raise SystemExit(f"Section order is wrong: {slugs}")

    manifest = {
        "student": "Esteban Caviedes",
        "course": "Writing and Rhetoric (ENG 1001E)",
        "section": "NRC 4914",
        "institution": "Universidad San Francisco de Quito",
        "instructor": "Jennifer Pilpe",
        "date": "December 16, 2026",
        "sections": manifest_sections,
    }
    (DATA_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (DATA_DIR / "plaintext.json").write_text(
        json.dumps(plaintext, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Extracted {file_count} files into {DOCS_DIR}")
    print(f"Reading views in {READING_DIR}")
    for section in manifest_sections:
        names = ", ".join(doc["originalName"] for doc in section["documents"])
        print(f"  {section['number']}. {section['title']} — {names}")


if __name__ == "__main__":
    main()
