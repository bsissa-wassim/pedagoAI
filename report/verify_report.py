"""Read-only document/evidence checks; writes report QA and temporary previews."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pypdf import PdfReader
from PIL import Image, ImageDraw, ImageOps

root = Path(__file__).resolve().parent
preview = root.parent / "tmp/pdfs/pedagoai-final"
preview.mkdir(parents=True, exist_ok=True)
pdf = root / "pedagoai_report.pdf"
reader = PdfReader(pdf)
log = (root / "pedagoai_report.log").read_text(encoding="utf-8", errors="replace")
aux = (root / "pedagoai_report.aux").read_text(encoding="utf-8")
labels = re.findall(r"\\newlabel\{([^}]+)\}", aux)
cited = set(re.findall(r"\\citation\{([^}]+)\}", aux))
bibkeys = set(re.findall(r"\\bibcite\{([^}]+)\}", aux))
assert cited <= bibkeys, (cited - bibkeys)
assert len(labels) == len(set(labels)), "Duplicate LaTeX labels"
assert not re.search(r"Overfull|undefined|multiply defined|Missing character", log, re.I)
subprocess.run(["pdftotext", "-layout", str(pdf), str(preview / "text.txt")], check=True)
page_text = (preview / "text.txt").read_text(encoding="utf-8").split("\f")
assert all(text.strip() for text in page_text[:len(reader.pages)])
assert "??" not in "".join(page_text)
assert all(not page.images for page in reader.pages), "Expected vector-only report figures"

summary = json.loads((root / "experiment/summary.json").read_text(encoding="utf-8"))
result = json.loads((root / "experiment/result.json").read_text(encoding="utf-8"))
assert summary["agents"] == result["agents"]
assert summary["status"] == result["status"] == "Completed"
assert abs(summary["wall_seconds"] - (result["finished_at"] - result["started_at"])) < .001
assert result["results"]["validation_report"]["status"] == "ready_for_review"
assert result["results"]["validation_report"]["issues"] == []
visual = result["results"]["visual_assets"]
assets = visual["diagrams"] + ([visual["concept_graph"]] if visual.get("concept_graph") else [])
for asset in assets:
    data = (root / "experiment" / (asset["asset_id"] + ".png")).read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    assert hashlib.sha256(data).hexdigest() == asset["source"]["content_hash"]

subprocess.run(["pdftotext", "-bbox", str(pdf), str(preview / "bounds.html")], check=True)
ns = {"x": "http://www.w3.org/1999/xhtml"}
pages = ET.parse(preview / "bounds.html").getroot().findall(".//x:page", ns)
out_of_bounds = [
    {"page": i + 1, "word": word.text}
    for i, page in enumerate(pages)
    for word in page.findall(".//x:word", ns)
    if float(word.attrib["xMin"]) < 60 or float(word.attrib["xMax"]) > 534
    or float(word.attrib["yMin"]) < 25 or float(word.attrib["yMax"]) > 820
]
assert not out_of_bounds, out_of_bounds
subprocess.run(["pdftoppm", "-scale-to", "1100", "-png", str(pdf), str(preview / "page")], check=True)
previews = sorted(preview.glob("page-*.png"))
assert len(previews) == len(reader.pages)
width, height = 300, 450
sheet = Image.new("RGB", (width * 5, height * ((len(previews) + 4) // 5)), "#d7dfe5")
draw = ImageDraw.Draw(sheet)
for i, path in enumerate(previews):
    x, y = (i % 5) * width, (i // 5) * height
    sheet.paste(ImageOps.contain(Image.open(path), (width - 10, height - 25)), (x + 5, y + 22))
    draw.text((x + 8, y + 5), str(i + 1), fill="black")
sheet.save(preview / "contact.png")

qa = {
    "language": "English",
    "pdf_pages": len(reader.pages),
    "numbered_figures": len(re.findall(r"\\contentsline \{figure\}", (root / "pedagoai_report.lof").read_text(encoding="utf-8"))),
    "numbered_tables": len(re.findall(r"\\contentsline \{table\}", (root / "pedagoai_report.lot").read_text(encoding="utf-8"))),
    "bibliography_entries": len(bibkeys),
    "equation_labels": len([label for label in labels if label.startswith("eq:")]),
    "undefined_references": False,
    "duplicate_labels": False,
    "overfull_boxes": False,
    "missing_glyphs": False,
    "text_outside_checked_bounds": out_of_bounds,
    "all_figures_vector": True,
    "recorded_experiment_consistency": "passed",
    "recorded_asset_integrity": "passed",
    "new_application_experiment_run": False,
    "application_code_modified": False,
    "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
    "evidence_sha256": {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((root / "experiment").iterdir()) if path.is_file()
    },
    "visual_review": "pending",
    "preview_directory": str(preview.relative_to(root.parent)),
}
(root / "verification.json").write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in qa.items() if k not in {"evidence_sha256", "pdf_sha256"}}, indent=2))
