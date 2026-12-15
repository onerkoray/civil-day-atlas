"""Check this release against its internal digest manifest, using only standard Python.

Every listed file must match its SHA-256 digest, and every file in the package must be
listed. Build outputs, caches and version-control folders are ignored.
"""

from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parent
IGNORED_DIRS = {".git", "target", "build", "build-dense", "__pycache__", "dist", "node_modules", ".venv", ".mypy_cache", ".ruff_cache"}
lines = (root / "SHA256SUMS").read_text(encoding="utf8").splitlines()
listed = set()
for line in lines:
    digest, name = line.split("  ", 1)
    p = (root / name).resolve()
    if root not in p.parents or not p.is_file() or sha256(p.read_bytes()).hexdigest() != digest:
        raise SystemExit("Mismatch: " + name)
    listed.add(name)

unlisted = []
for p in root.rglob("*"):
    rel = p.relative_to(root)
    if any(part in IGNORED_DIRS or part.endswith(".egg-info") for part in rel.parts):
        continue
    if p.is_file() and rel.as_posix() not in listed and rel.as_posix() != "SHA256SUMS":
        unlisted.append(rel.as_posix())
if unlisted:
    raise SystemExit("Not in SHA256SUMS: " + ", ".join(sorted(unlisted)[:10]))
print(f"PASS · {len(lines)} packaged file hashes match and no file is unlisted")
