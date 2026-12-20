"""Compare built Engee files with the baseline, ignoring ZIP metadata."""
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def artifacts(folder):
    return {p.name for p in folder.iterdir() if p.suffix in {".engee", ".ngscript"}}


def compare(expected, actual):
    if expected.suffix == ".ngscript":
        if expected.read_bytes() != actual.read_bytes():
            yield "различается содержимое ноутбука"
        return
    with ZipFile(expected) as left, ZipFile(actual) as right:
        if len(set(right.namelist())) != len(right.namelist()):
            yield "повторяющиеся имена файлов в архиве"
        for name in sorted(set(left.namelist()) | set(right.namelist())):
            if name not in left.namelist():
                yield f"+ {name}"
            elif name not in right.namelist():
                yield f"- {name}"
            elif left.read(name) != right.read(name):
                yield f"изменён {name}"


def main():
    reference, build = ROOT / "reference", ROOT / "build"
    expected, actual = artifacts(reference), artifacts(build)
    if not expected:
        raise SystemExit("Нет эталонов в reference/")
    failed = False
    for name in sorted(expected | actual):
        if name not in expected:
            errors = ["нет эталона"]
        elif name not in actual:
            errors = ["нет в build/"]
        else:
            try:
                errors = list(compare(reference / name, build / name))
            except (BadZipFile, OSError) as exc:
                errors = [str(exc)]
        print(name, ", ".join(errors) if errors else "OK")
        failed |= bool(errors)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
