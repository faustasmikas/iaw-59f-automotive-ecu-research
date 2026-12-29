"""Bundle the offline 59F menu and its standalone HTML targets. Python 3.9+."""
import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MENU = ROOT / "interactive/index.html"
OUTPUT = MENU.with_name("59F-interactive.zip")
# The other HTML files are either generator inputs or served by a local Go app.
TEMPLATES = {"analysis/load-model/template.html", "calibration/HW023/source/viewer.html"}


def bundle():
    sources = {
        file.relative_to(ROOT).as_posix()
        for folder in ("analysis", "calibration", "wiring")
        for file in (ROOT / folder).rglob("*.html")
    } - TEMPLATES
    menu = MENU.read_text(encoding="utf-8")
    links = set(re.findall(r'href="\.\./([^"#]+\.html)', menu))
    if links != sources:
        raise SystemExit(f"Update the menu and page inventory: {links ^ sources}")
    files = {}
    readme = MENU.with_name("README.md").read_text(encoding="utf-8")
    for path in sorted(links):
        if f"](../{path})" not in readme:
            raise SystemExit(f"Missing from interactive/README.md: {path}")
        short = "pages/" + path
        menu = menu.replace('href="../' + path, 'href="' + short)
        files[short] = (ROOT / path).read_bytes()
    if 'href="../' in menu:
        raise SystemExit("Unexpected external path in offline menu")
    return {"index.html": menu.encode("utf-8"), **files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check without writing")
    args = parser.parse_args()
    files = bundle()
    if not args.check:
        with ZipFile(OUTPUT, "w") as archive:
            for name, data in files.items():
                entry = ZipInfo(name)
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(OUTPUT) as archive:
        if sorted(archive.namelist()) != sorted(files):
            raise SystemExit("Archive inventory differs from menu")
        for name, data in files.items():
            if archive.read(name) != data:
                raise SystemExit(f"Stale page: {name}")
    print(f"Verified the menu and {len(files) - 1} offline pages.")


if __name__ == "__main__":
    main()
