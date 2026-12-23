# -*- coding: utf-8 -*-
# REMEDY: DRIFT -> the text was edited in docs/ by hand: move the same bytes into the source (src/app-privacy.json, a src/elle-sayfalar/
# file named by "handBody", src/tasinan-legal.json, src/paylasilan-politika.*.md or the tool in tools/), then rerun this check.
# NO_SOURCE -> a page under docs/ that no generator writes: add its source to a generator.
"""Does docs/ equal what the source builds? GitHub Pages serves docs/ as it is, so a sentence that lives only in docs/ is lost by the next build.

Runs every generator (src/build.py, tools/yasal-sayfa-uret.py, -tasi.py, -paylasilan.py) with file writes held in memory, so nothing on
disk changes, and compares each produced file with docs/ (line endings aside). An HTML page that no generator writes is reported too.
Usage:  python tools/docs-kaynak-kontrol.py                  (checks the working tree)
        python tools/docs-kaynak-kontrol.py --commit <sha>   (checks that commit; generators, sources and docs are read from git)
Exit:   0 equal | 1 drift or a page without source | 2 could not run.
Negative controls: tests/test_docs_kaynak.py
"""
import contextlib
import io
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATORS = ("src/build.py", "tools/yasal-sayfa-uret.py", "tools/yasal-sayfa-tasi.py", "tools/yasal-sayfa-paylasilan.py")
# Google Search Console ownership file: not a page, written by nobody.
VERIFICATION = re.compile(r"docs/google[0-9a-f]+\.html")


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def build(commit=None):
    """Run the generators; return ({repo path: produced text}, reader(repo path) -> text, list of files under docs/)."""
    produced = {}
    real_read, real_exists = Path.read_text, Path.exists
    real_write, real_mkdir, real_touch = Path.write_text, Path.mkdir, Path.touch
    tracked = set(_git("ls-tree", "-r", "--name-only", commit).decode("utf-8").splitlines()) if commit else None

    def rel(path):
        try:
            return Path(path).resolve().relative_to(ROOT).as_posix()
        except ValueError:
            return None

    def reader(name):
        if commit:
            return _git("show", f"{commit}:{name}").decode("utf-8").replace("\r\n", "\n")
        return real_read(ROOT / name, encoding="utf-8")

    def read_text(self, *args, **kwargs):
        name = rel(self)
        if name is None:
            return real_read(self, *args, **kwargs)
        return produced[name] if name in produced else reader(name)

    def exists(self, *args, **kwargs):
        name = rel(self)
        if name is None or tracked is None:
            return name in produced or real_exists(self, *args, **kwargs)
        return name in produced or name in tracked

    def write_text(self, data, *args, **kwargs):
        name = rel(self)
        if name is None:
            raise RuntimeError(f"generator writes outside the repository: {self}")
        produced[name] = data
        return len(data)

    Path.read_text, Path.exists, Path.write_text = read_text, exists, write_text
    Path.mkdir, Path.touch = (lambda self, *a, **k: None), (lambda self, *a, **k: None)
    try:
        for script in GENERATORS:
            space = {"__name__": "generator", "__file__": str(ROOT / script)}
            exec(compile(reader(script), str(ROOT / script), "exec"), space)
            entry = space["main"]
            with contextlib.redirect_stdout(io.StringIO()):
                code = entry() if script == "src/build.py" else entry([])
            if code:
                raise RuntimeError(f"{script} returned {code}")
    finally:
        Path.read_text, Path.exists, Path.write_text = real_read, real_exists, real_write
        Path.mkdir, Path.touch = real_mkdir, real_touch
    if commit:
        docs = sorted(n for n in tracked if n.startswith("docs/"))
    else:
        docs = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").rglob("*") if p.is_file())
    return produced, reader, docs


def compare(produced, reader, docs):
    """(drifted files, HTML pages no generator writes)."""
    present = set(docs)
    drift = sorted(n for n, text in produced.items()
                   if n.startswith("docs/") and (n not in present or reader(n).replace("\r\n", "\n") != text))
    orphan = sorted(n for n in docs if n.endswith(".html") and n not in produced and not VERIFICATION.fullmatch(n))
    return drift, orphan


def main(argv):
    if argv and not (len(argv) == 2 and argv[0] == "--commit"):
        print("NOT_RUN unknown flag:", argv[0])
        return 2
    try:
        produced, reader, docs = build(argv[1] if argv else None)
        drift, orphan = compare(produced, reader, docs)
    except Exception as e:  # any failure to build is "could not run", never a pass
        print(f"NOT_RUN {type(e).__name__}: {e}")
        return 2
    for name in drift:
        print("DRIFT", name)
    for name in orphan:
        print("NO_SOURCE", name)
    pages = sum(n.endswith(".html") for n in produced)
    print(f"{'FAIL' if drift or orphan else 'PASS'} built {len(produced)} files ({pages} HTML), drift {len(drift)}, without source {len(orphan)}")
    return 1 if drift or orphan else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
