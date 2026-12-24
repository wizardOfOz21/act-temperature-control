"""Build the assignment and report views without replacing unreviewed Word edits."""
from pathlib import Path
from hashlib import sha256
import argparse
import re
import subprocess
import tempfile
import sys
import xml.etree.ElementTree as ET

VIEW = Path(__file__).resolve().parents[1]
MODEL = VIEW.parent / "model/report"
BUILD = VIEW / "build"
DOCX = BUILD / "draft.docx"
STAMP = DOCX.with_suffix(".docx.sha256")


def digest(path):
    return sha256(path.read_bytes()).hexdigest() if path.exists() else None


def details():
    values = {}
    for name in ("details.tex", "details.local.tex"):
        file = MODEL / name
        if file.exists():
            values.update(re.findall(r"\\(?:new|renew)command\{\\(\w+)\}\{([^{}]*)\}", file.read_text()))
    return values


def render_figures(tmp):
    from plots import render, render_search
    render_search(MODEL / "data/trials.csv", tmp)
    render(MODEL / "data/engee.csv.gz", tmp)
    for name in ("engee-overview", "engee-chamber", "engee-heater"):
        (tmp / f"{name}.png").write_bytes((MODEL.parent / f"docs/{name}.png").read_bytes())
    # Crop standalone titles since the report adds numbered captions.
    for name, top, bottom in (
        ("sar", 0, 650),
        ("stabilization", 0, 570),
        ("thermo-sar-simple", 70, 475),
        ("thermo-sar", 70, 682),
        ("reaction-method", 0, 640),
        ("pid-controller", 0, 574),
        ("pid-p", 0, 404),
        ("pid-i", 0, 404),
        ("pid-d", 0, 404),
        ("temperature-quality", 0, 570),
    ):
        svg = ET.parse(MODEL.parent / f"docs/{name}.svg").getroot()
        svg.set("viewBox", f"0 {top} {svg.get('width')} {bottom - top}")
        svg.set("height", str(bottom - top))
        subprocess.run(["rsvg-convert", "-w", "2400", "-o", tmp / f"{name}.png"],
                       input=ET.tostring(svg, encoding="utf-8"), check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", nargs="?", choices=["all", "docx", "pdf", "assignment"], default="all")
    target = parser.parse_args().target
    before = digest(DOCX)
    if target in ("all", "docx") and before and (not STAMP.exists() or STAMP.read_text().strip() != before):
        sys.exit("DOCX изменён вручную. Перенесите правки в модель и подтвердите сверку по AGENTS.md.")
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="act-report-") as tmp:
        build(target, before, Path(tmp))


def comparison_colors(tmp):
    # Rank distinct values within each column so outliers don't hide small differences.
    palette = ["9ADDB0", "D1ECA8", "FFE7A1", "FFBF91", "F69391"]
    source = (MODEL / "sections/results.tex").read_text()
    cells = re.findall(r"\\resultcell\{(\d+)\}\{([\d,]+)\}", source)
    colors = {}
    for column in set(c for c, _ in cells):
        values = sorted({v for c, v in cells if c == column},
                        key=lambda v: float(v.replace(",", ".")))
        for rank, value in enumerate(values):
            colors[int(column), value] = palette[round(4 * rank / max(1, len(values)-1))]
    (tmp / "colors.tex").write_text("".join(
        f"\\definecolor{{score{col}v{value.replace(',', 'p')}}}{{HTML}}{{{color}}}\n"
        for (col, value), color in sorted(colors.items())))
    return colors


def build(target, before, tmp):
    if target != "assignment":
        colors = comparison_colors(tmp)
        render_figures(tmp)
    if target != "docx":
        views = ("assignment",) if target == "assignment" else ("report", "assignment")
        for view in views:
            subprocess.run(["sh", VIEW / "tooling/pdf.sh", view, tmp], check=True)
    if target in ("pdf", "assignment"):
        return
    sys.path.insert(0, str(VIEW / "src/docx"))
    from layout import compose
    draft = tmp / DOCX.name
    subprocess.run(["pandoc", "-f", "latex", "full.tex", "--resource-path", f".:{tmp}",
                    "-o", draft], cwd=MODEL, check=True)
    compose(draft, details(), VIEW / "src/emblem.png", colors)
    if before != digest(DOCX):
        sys.exit("DOCX изменился во время сборки.")
    draft.replace(DOCX)
    STAMP.write_text(digest(DOCX) + "\n")


if __name__ == "__main__":
    main()
