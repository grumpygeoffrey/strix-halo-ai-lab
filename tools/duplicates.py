"""Read-only duplicate report for one trusted, idle local directory tree."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import stat


EXTENSIONS = ('.gguf', '.strata', '.safetensors', '.tar.gz', '.zip')


def linked(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def signature(st):
    if linked(st) or not stat.S_ISREG(st.st_mode) or not st.st_ino:
        raise OSError('Expected a regular file with stable identity')
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_nlink


def digest(path, expected):
    if signature(path.lstat()) != expected:
        raise OSError('File changed before reading')
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        if signature(os.fstat(stream.fileno())) != expected:
            raise OSError('Opened a different file')
        while chunk := stream.read(1024 * 1024):
            sha.update(chunk)
        if signature(os.fstat(stream.fileno())) != expected:
            raise OSError('File changed during reading')
    return sha.hexdigest()


def scan(root):
    info = root.lstat()
    if linked(info) or not stat.S_ISDIR(info.st_mode):
        raise NotADirectoryError('Use a real directory, not a link')
    pending = [root]
    seen = set()
    by_size = defaultdict(dict)
    skipped = 0
    while pending:
        folder = pending.pop()
        st = folder.lstat()
        if linked(st) or not stat.S_ISDIR(st.st_mode) or not st.st_ino:
            raise OSError('Directory changed or unsupported')
        identity = st.st_dev, st.st_ino
        if identity in seen:
            continue
        seen.add(identity)
        for path in sorted(folder.iterdir()):
            st = path.lstat()
            if linked(st) or st.st_dev != info.st_dev:
                skipped += 1
            elif stat.S_ISDIR(st.st_mode):
                pending.append(path)
            elif (stat.S_ISREG(st.st_mode) and st.st_size and
                  path.name.lower().endswith(EXTENSIONS)):
                sig = signature(st)
                entries = by_size[st.st_size]
                old, names = entries.setdefault(sig[:2], (sig, []))
                if old != sig:
                    raise OSError('Inconsistent file metadata')
                names.append(path)
    groups = []
    for size, entries in sorted(by_size.items()):
        if len(entries) < 2:
            continue
        hashes = defaultdict(list)
        for sig, names in entries.values():
            key = digest(names[0], sig)
            hashes[key].append([p.relative_to(root).as_posix() for p in names])
        for key, files in sorted(hashes.items()):
            if len(files) > 1:
                groups.append(dict(bytes_per_file=size, sha256=key, files=files))
    for entries in by_size.values():
        for sig, names in entries.values():
            if any(signature(p.lstat()) != sig for p in names):
                raise OSError('Directory contents changed; retry when idle')
    return dict(groups=groups, skipped_links_or_other_devices=skipped,
                distinct_candidates=sum(map(len, by_size.values())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(scan(args.directory), indent=2))
    except OSError as error:
        parser.exit(1, f'Incomplete scan ({type(error).__name__}); check access and file stability.\n')
