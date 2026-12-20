"""Build the assignment and report views without replacing unreviewed Word edits."""
from pathlib import Path
from hashlib import sha256
import argparse
import re
import subprocess
import tempfile
import sys

VIEW = Path(__file__).resolve().parents[1]
MODEL = VIEW.parent / "model/report"
BUILD = VIEW / "build"
DOCX = BUILD / "report.docx"
STAMP = BUILD / "report.docx.sha256"


def digest(path):
    return sha256(path.read_bytes()).hexdigest() if path.exists() else None


def details():
    values = {}
    for name in ("details.tex", "details.local.tex"):
        file = MODEL / name
        if file.exists():
            values.update(re.findall(r"\\(?:new|renew)command\{\\(\w+)\}\{([^{}]*)\}", file.read_text()))
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", nargs="?", choices=["all", "docx", "pdf", "assignment"], default="all")
    target = parser.parse_args().target
    before = digest(DOCX)
    if target in ("all", "docx") and before and (not STAMP.exists() or STAMP.read_text().strip() != before):
        sys.exit("DOCX изменён вручную. Перенесите правки в модель и подтвердите сверку по AGENTS.md.")
    BUILD.mkdir(parents=True, exist_ok=True)
    emblem = VIEW / "src/emblem.png"
    if target != "docx":
        views = ("assignment",) if target == "assignment" else ("report", "assignment")
        for view in views:
            subprocess.run(["sh", VIEW / "tooling/pdf.sh", view], check=True)
    if target in ("pdf", "assignment"):
        return
    sys.path.insert(0, str(VIEW / "src/docx"))
    from layout import compose
    with tempfile.TemporaryDirectory(prefix="act-report-") as tmp:
        draft = Path(tmp) / "report.docx"
        subprocess.run(["pandoc", "-f", "latex", "full.tex", "-o", draft], cwd=MODEL, check=True)
        compose(draft, details(), emblem)
        if before != digest(DOCX):
            sys.exit("DOCX изменился во время сборки.")
        draft.replace(DOCX)
        STAMP.write_text(digest(DOCX) + "\n")


if __name__ == "__main__":
    main()
