"""Reconcile a CSV attachment inventory against local files."""
import argparse
import sys
import csv
import hashlib
import json
import re
import shutil
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from report import save, table


def names(cell):
    # Keep commas inside a filename unless they follow a parenthesized URL.
    for part in re.split(r"[\n;]|(?<=\)),\s*", cell):
        value = part.strip()
        if not value:
            continue
        value = re.sub(r"\s*\(https?://[^)]*\)$", "", value, flags=re.I)
        if value.lower().startswith(("https://", "http://")):
            value = unquote(urlsplit(value).path.split("/")[-1])
        if not value or value in (".", "..") or re.search(r"[\\/:]", value):
            yield None
        else:
            yield value


def safe(text):
    return re.sub(r"[^a-zA-Z0-9_.-]+", "-", text).strip(".-")[:80] or "item"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def collect(sheet, library, output, fields, group, where=None, preview=False, archive=False):
    library = library.resolve(strict=True)
    if not library.is_dir() or output.resolve().is_relative_to(library):
        raise ValueError("Choose an output outside the source library")
    if archive and preview:
        raise ValueError("Archive requires a copy run")
    condition = where.partition("=") if where else None
    if condition and not condition[1]:
        raise ValueError("Use --where Column=Value")
    with sheet.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        cols = reader.fieldnames or []
        expected = set(fields) | {group}
        if condition:
            expected.add(condition[0])
        if expected - set(cols) or len(cols) != len(set(cols)):
            raise ValueError(f"Check columns. Available names: {cols}")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError("Bad CSV row width")

    index = defaultdict(list)
    for file in sorted(library.rglob("*")):
        if (file.is_file() and not file.is_symlink() and file.resolve() == file
                and file.resolve().is_relative_to(library)):
            index[file.name.casefold()].append(file)

    output.mkdir(parents=True)
    manifest = []
    groups = {}
    seen = {}
    hashes = {}
    for number, row in enumerate(rows, 2):
        if condition and row[condition[0]] != condition[2]:
            continue
        label = row[group].strip() or "Unassigned"
        folder = groups.setdefault(label, f"{len(groups)+1:03}-{safe(label)}")
        for field in fields:
            for name in names(row[field]):
                item = dict(row=number, group=label, column=field, name=name or "",
                            status="invalid", path="", sha256="", size="")
                manifest.append(item)
                if name is None:
                    continue
                candidates = index[name.casefold()]
                if len(candidates) != 1:
                    item["status"] = "ambiguous" if candidates else "missing"
                    continue
                src = candidates[0]
                if src not in hashes:
                    hashes[src] = digest(src)
                checksum = hashes[src]
                item.update(sha256=checksum, size=src.stat().st_size)
                key = (folder, checksum)
                if key in seen:
                    item.update(status="duplicate", path=seen[key])
                    continue
                relative = f"files/{folder}/{len(manifest):05}-{safe(src.stem)}{src.suffix}"
                if not preview:
                    target = output / relative
                    target.parent.mkdir(exist_ok=True, parents=True)
                    with src.open("rb") as inp, target.open("xb") as out:
                        shutil.copyfileobj(inp, out)
                    if digest(target) != checksum:
                        raise OSError("Copy verification failed")
                seen[key] = relative
                item.update(status="planned" if preview else "copied", path=relative)

    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf8")
    pending = sum(not item["path"] for item in manifest)
    summary = f"{len(manifest)} references · {len(seen)} unique group files · {pending} unresolved"
    keys = ["row", "group", "column", "name", "status", "size", "path"]
    save(output, "Parcelgrove", summary, table(["Row", "Group", "Column", "File", "Result", "Bytes", "Path"], ([m[k] for k in keys] for m in manifest)))
    if archive:
        with zipfile.ZipFile(output / "collection.zip", "x", zipfile.ZIP_DEFLATED) as bundle:
            for relative in ["manifest.json", "index.html", *seen.values()]:
                bundle.write(output / relative, relative)
    return manifest


def verify(folder):
    root = folder.resolve()
    failed = []
    for item in json.loads((root / "manifest.json").read_text(encoding="utf8")):
        if item["status"] == "planned":
            raise ValueError("Preview manifests have no files to verify")
        if item["status"] != "copied":
            continue
        file = (root / item["path"]).resolve()
        if (not file.is_relative_to(root) or not file.is_file()
                or digest(file) != item["sha256"]):
            failed.append(item["path"])
    return failed


def demo(folder):
    folder.mkdir(parents=True)
    library = folder / "library"
    library.mkdir()
    (library / "agenda.txt").write_text("Morning walk at nine", encoding="utf8")
    (library / "route.txt").write_text("Follow the blue trail", encoding="utf8")
    for branch in ["east", "west"]:
        (library / branch).mkdir()
        (library / branch / "notes.txt").write_text(branch, encoding="utf8")
    sheet = folder / "events.csv"
    with sheet.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Event", "Files", "Stage"])
        writer.writerow(["Trail walk", "agenda.txt (https://example.invalid/a), route.txt (https://example.invalid/b)", "Open"])
        writer.writerow(["Trail walk", "agenda.txt;poster.txt", "Open"])
        writer.writerow(["Garden visit", "notes.txt", "Draft"])
    return collect(sheet, library, folder / "collection", ["Files"], "Event", archive=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for command in ["demo", "verify"]:
        subs.add_parser(command).add_argument("folder", type=Path)
    run = subs.add_parser("collect")
    for key in ["sheet", "library", "output"]:
        run.add_argument(key, type=Path)
    run.add_argument("--field", required=True, action="append")
    run.add_argument("--group", required=True)
    run.add_argument("--where")
    run.add_argument("--preview", action="store_true")
    run.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    if args.command == "verify":
        failed = verify(args.folder)
        if failed:
            raise SystemExit("Missing or changed: " + ", ".join(failed))
        print("All recorded copies verified")
        return
    if args.command == "demo":
        data = demo(args.folder)
        output = args.folder / "collection"
    else:
        data = collect(args.sheet, args.library, args.output, args.field, args.group,
                       args.where, args.preview, args.archive)
        output = args.output
    print(len(data), "references reviewed. Open", output / "index.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    main()
