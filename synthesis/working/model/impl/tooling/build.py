"""Pack Engee models and notebooks without executing Julia."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
BUILD = ROOT / "build"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def pack_model(source, dest):
    files = sorted(source.glob("*.json"))
    if not {"model.json", "root.json"} <= {p.name for p in files}:
        raise ValueError(f"Incomplete model: {source}")
    # Keep the Engee header first and use a fixed ZIP timestamp.
    files.sort(key=lambda p: p.name != "model.json")
    with ZipFile(dest, "w") as archive:
        for path in files:
            data = json.dumps(read_json(path), ensure_ascii=False, allow_nan=False,
                              separators=(",", ":"))
            archive.writestr(ZipInfo(path.name), data.encode(), ZIP_DEFLATED)


def pack_notebook(source, dest, models):
    notebook = read_json(source / "notebook.json")
    cells = notebook["cells"]
    for cell in cells:
        path = source / cell.pop("file")
        cell["source"] = [path.read_text(encoding="utf-8")]
    # Keep the supplied demonstration plots only for their original inputs.
    snapshot = source / "outputs.json"
    if snapshot.exists():
        saved = read_json(snapshot)
        digest = hashlib.sha256(json.dumps(notebook, ensure_ascii=False).encode())
        for model in saved["models"]:
            for path in sorted((models / model).glob("*.json")):
                digest.update(path.name.encode())
                digest.update(path.read_bytes())
        if digest.hexdigest() == saved["sha256"]:
            for cell in cells:
                if cell["id"] in saved["outputs"]:
                    cell["outputs"] = saved["outputs"][cell["id"]]
        else:
            print(f"{source.name}: исходники изменились, старые результаты исключены")
    dest.write_text(json.dumps(notebook, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf-8")


def build():
    models = SRC / "models"
    notebooks = SRC / "notebooks"
    with TemporaryDirectory(dir=ROOT) as tmp:
        for folder, suffix in [(models, ".engee"), (notebooks, ".ngscript")]:
            for source in sorted(folder.iterdir()):
                if not source.is_dir() or source.name.startswith("."):
                    continue
                dest = Path(tmp) / (source.name + suffix)
                if folder == models:
                    pack_model(source, dest)
                else:
                    pack_notebook(source, dest, models)
        BUILD.mkdir(exist_ok=True)
        for artifact in sorted(Path(tmp).iterdir()):
            artifact.replace(BUILD / artifact.name)
            print(f"build/{artifact.name}")


if __name__ == "__main__":
    build()
