"""Copy the DeClim source code into a clone of the GitHub repository (used by publish_release).

Usage:
    python release_kit/copy_sources.py <project folder> <repository clone>

Copied: ringclim.py, the newest detrend_advisor*.py, build and release scripts, requirements,
VERSION.txt, CHANGELOG.md, dendro_modules (*.py, *.geojson), release_kit (*.py), icons, the files directly in docs/ (no subfolders, no manuscripts/reviews/e-mails),
and from github/: README.md, LICENSE, CITATION.cff, gitignore.txt -> .gitignore, zenodo.json -> .zenodo.json.
Never copied: __pycache__, macOS "._*" and .DS_Store files, virtual environments, build/dist/release.
Works the same on Windows and macOS (standard library only).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

TOP_FILES = ["ringclim.py", "make_icons.py", "build.bat", "build.sh", "requirements.txt",
             "requirements-build.txt", "VERSION.txt", "CHANGELOG.md", "publish_release.bat",
             "publish_release.sh", "RELEASE_HOWTO_RU.txt"]
TREES = [("dendro_modules", {".py", ".geojson"}), ("release_kit", {".py"}),
         ("icons", None)]
# docs: only the files directly in docs/ (user guide, example data) - never its subfolders,
# which may hold manuscripts, co-author reviews or e-mails
DOCS_TOP_EXT = {".pdf", ".docx", ".md", ".zip", ".png", ".jpg", ".txt"}
PRIVATE_NAME = __import__("re").compile(
    r"(?i)(manuscript|review|reviewer|co-?author|tracked|response|remaining tasks|comments needing|"
    r"^re__|\.eml$|\.msg$|\.mbox$|draft|submission|_pjk|_ak\b|\btw\b|^cn_)")
GITHUB = [("README.md", "README.md"), ("LICENSE", "LICENSE"),
          ("gitignore.txt", ".gitignore"), ("zenodo.json", ".zenodo.json"), ("CITATION.cff", "CITATION.cff")]


def _skip(p: Path) -> bool:
    return (p.name.startswith("._") or p.name == ".DS_Store"
            or "__pycache__" in p.parts or p.suffix == ".pyc")


COPIED: set = set()


def _copy(src: Path, dst: Path) -> None:
    COPIED.add(dst.resolve())
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)  # contents only: no macOS extended attributes / "._" files


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    root, stage = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if not (stage / ".git").is_dir():
        print(f"ERROR: {stage} is not a git clone")
        return 1
    n = 0
    files = list(TOP_FILES)
    da = sorted((p for p in root.glob("detrend_advisor*.py") if not _skip(p)),
                key=lambda p: p.stat().st_mtime, reverse=True)
    if da:
        files.append(da[0].name)
    for name in files:
        src = root / name
        if src.is_file():
            _copy(src, stage / name); n += 1
    for folder, exts in TREES:
        base = root / folder
        if not base.is_dir():
            continue
        for src in base.rglob("*"):
            if not src.is_file() or _skip(src.relative_to(root)):
                continue
            if exts is not None and src.suffix.lower() not in exts:
                continue
            _copy(src, stage / src.relative_to(root)); n += 1
    docs = root / "docs"
    if docs.is_dir():
        for src in sorted(docs.iterdir()):
            if not src.is_file() or _skip(src.relative_to(root)) or src.suffix.lower() not in DOCS_TOP_EXT:
                continue
            if PRIVATE_NAME.search(src.name):
                print(f"  NOT published (looks private): docs/{src.name}")
                continue
            _copy(src, stage / "docs" / src.name); n += 1
        for sub in sorted(p for p in docs.iterdir() if p.is_dir()):
            print(f"  NOT published (subfolder): docs/{sub.name}/")
    for src_name, dst_name in GITHUB:
        src = root / "github" / src_name
        if src.is_file():
            _copy(src, stage / dst_name); n += 1
    # files tracked in the clone but no longer copied (e.g. removed or private) are deleted from it
    import subprocess
    tracked = subprocess.run(["git", "-C", str(stage), "ls-files"], capture_output=True, text=True).stdout.splitlines()
    for rel in tracked:
        if (stage / rel).resolve() not in COPIED and (stage / rel).is_file():
            (stage / rel).unlink()
            print(f"  removed from the repository: {rel}")
    # remove macOS metadata files that may already sit in the clone (e.g. on exFAT drives)
    for p in stage.rglob("._*"):
        if ".git" not in p.relative_to(stage).parts and p.is_file():
            p.unlink()
    print(f"Copied {n} files to {stage}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
