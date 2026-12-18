"""Assemble TextDrop's portable and matching source archives."""

import os
import subprocess
import sys
import tomllib
from importlib.metadata import distributions
from pathlib import Path
from runpy import run_path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    ".gitattributes",
    ".gitignore",
    "CHANGELOG.md",
    "LICENSE",
    "PORTABLE_README.txt",
    "README.md",
    "README.en.md",
    "pyproject.toml",
    "run.bat",

)
SOURCE_PATTERNS = ("assets/*.ico", "assets/*.png", "image/README/*.png", "docs/*.md", "docs/images/*.png", "scripts/*.ps1", "scripts/*.py", "src/textdrop/**/*.py")


def release_version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as project_file:
        project_version = tomllib.load(project_file)["project"]["version"]
    package_version = run_path(str(ROOT / "src/textdrop/__init__.py"))["__version__"]
    if project_version != package_version:
        raise ValueError("Versions in pyproject.toml and src/textdrop/__init__.py must match.")
    return project_version


def copy_dependency_notices(app_dir: Path) -> None:
    for dependency in distributions():
        for entry in dependency.files or ():
            if len(entry.parts) < 2 or not entry.parts[0].endswith(".dist-info"):
                continue
            if entry.parts[1] != "licenses" and not entry.name.lower().startswith(("license", "licence", "copying", "notice")):
                continue
            original = Path(entry.locate())
            if original.is_file():
                target = app_dir / "Third-party notices" / entry
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(original, target)


def source_files() -> list[Path]:
    paths = {ROOT / name for name in SOURCE_FILES}
    for pattern in SOURCE_PATTERNS:
        paths.update(ROOT.glob(pattern))
    return sorted(paths)


def snapshot_source(destination: Path) -> None:
    for original in source_files():
        target = destination / original.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(original, target)


def freeze_application(release_dir: Path) -> None:
    source = ROOT / "src"
    stage = release_dir.parent
    icon = ROOT / "assets/app_icon.ico"
    windows = Path(os.environ["SystemRoot"])
    env = os.environ.copy()
    # Keep DLLs from unrelated environments such as Conda out of PyInstaller's scan.
    search_dirs = (Path(sys.executable).parent, Path(sys.base_prefix), windows / "System32", windows)
    env["PATH"] = os.pathsep.join(map(str, search_dirs))
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    command = [
        sys.executable, "-m", "PyInstaller",
        "--name", "TextDrop", "--onedir", "--windowed",
        "--icon", str(icon), "--add-data", f"{icon};assets",
        "--distpath", str(release_dir), "--workpath", str(stage / "work"), "--specpath", str(stage),
        str(source / "textdrop/app.py"),
    ]
    # An editable installation may also be on sys.path, so launch from the staged src directory.
    subprocess.run(command, cwd=source, env=env, check=True)


def create_archives(release_dir: Path) -> None:
    app_dir = release_dir / "TextDrop"
    if not (app_dir / "TextDrop.exe").is_file() or not (app_dir / "_internal").is_dir():
        raise FileNotFoundError("The TextDrop executable or bundled dependencies are missing.")

    copyfile(ROOT / "LICENSE", app_dir / "LICENSE")
    copyfile(ROOT / "PORTABLE_README.txt", app_dir / "README.txt")
    copy_dependency_notices(app_dir)

    portable_zip = release_dir.parent / f"{release_dir.name}.zip"
    with ZipFile(portable_zip, "x", ZIP_DEFLATED, compresslevel=5) as archive:
        for path in sorted(app_dir.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(release_dir))

    source_name = f"TextDrop-v{release_version()}-source"
    with ZipFile(release_dir.parent / f"{source_name}.zip", "x", ZIP_DEFLATED) as archive:
        for path in source_files():
            archive.write(path, Path(source_name) / path.relative_to(ROOT))


if __name__ == "__main__":
    if sys.argv[1:] == ["version"]:
        print(release_version())
    elif len(sys.argv) == 3 and sys.argv[1] == "snapshot":
        snapshot_source(Path(sys.argv[2]))
    elif len(sys.argv) == 3 and sys.argv[1] == "freeze":
        freeze_application(Path(sys.argv[2]))
    elif len(sys.argv) == 3 and sys.argv[1] == "archive":
        create_archives(Path(sys.argv[2]))
    else:
        raise SystemExit("Usage: package_release.py version | snapshot <directory> | {freeze,archive} <release-directory>")
