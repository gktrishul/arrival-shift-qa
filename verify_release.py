"""Verify tracked file integrity and detect unexpected files in a clean release tree.

The manifest is a review snapshot, not an authenticated signature. .git is ignored
only at the root; remove caches before running. Never regenerate to bypass a failure.
"""
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
MANIFEST = 'MANIFEST.sha256'


def verify(root):
    manifest = root / MANIFEST
    if manifest.is_symlink():
        raise ValueError('Manifest must not be a symlink')
    expected = {}
    for line in manifest.read_text(encoding='ascii').splitlines():
        m = re.fullmatch(r'([0-9a-f]{64})  ([a-zA-Z0-9._/-]+)', line)
        if m is None:
            raise ValueError('Invalid manifest line')
        digest, name = m.groups(); path = Path(name)
        if path.is_absolute() or path.as_posix() != name or set(path.parts) & {'..', '.git'} or name in expected or name == MANIFEST:
            raise ValueError('Unsafe or duplicate manifest entry')
        expected[name] = digest
    if not expected:
        raise ValueError('Empty manifest')
    actual = set()
    def visit(directory):
        for p in directory.iterdir():
            if p == root/'.git' and not p.is_symlink():
                continue
            if p.is_symlink():
                raise ValueError(f'Symlink not allowed: {p.name}')
            if p.is_dir():
                visit(p)
            elif p.is_file():
                if p != manifest:
                    actual.add(p.relative_to(root).as_posix())
            else:
                raise ValueError(f'Unsupported entry: {p.name}')
    visit(root)
    if actual != expected.keys():
        raise ValueError(f'File list differs: missing={sorted(expected.keys()-actual)}, extra={sorted(actual-expected.keys())}')
    for name in sorted(actual):
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != expected[name]:
            raise ValueError(f'Content differs: {name}')
    return len(actual)


if __name__ == '__main__':
    try:
        print(f'Verified {verify(ROOT)} files against {MANIFEST}.')
    except (OSError, ValueError) as e:
        sys.exit(f'Release verification failed: {e}')
