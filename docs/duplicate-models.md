# Recovering 86 GiB without dropping a model

On 27 December 2026 we consolidated identical copies of four NemoChonk packs (Compact, Ultra, Vision and DMTP5) and two runtime archives on one Windows NTFS volume. We kept the paths used by different installations. Free space rose by **86.01 GiB**. That is the observed volume change, not a promise about another library. We checked SHA-256, file identities and the production and rollback launch plans. This was not an inference test.

## Find candidates without changing files

Run [the scanner](../tools/duplicates.py) with Python 3.10+ from the repository root. Replace the example with one trusted local model directory. Use an ordinary account. Pause downloads and other writers first.

```powershell
python -B tools/duplicates.py "D:\Models"
```

The script prints JSON to the console. It does not delete, rename, relink or upload anything. It looks for non-empty `.gguf`, `.strata`, `.safetensors`, `.zip` and `.tar.gz` files, groups by size, collapses existing hard links by device and file ID, then hashes same-size candidates using SHA-256. A scan can read many gigabytes and affect disk caches. An access error or detected change stops the scan. Use a quiet, trusted tree: metadata checks cannot prevent racing writers. Avoid network, cloud and redirected folders. Detected reparse points, symbolic links and other volumes are skipped. Do not share the report without checking filenames.

Example `files` value (illustrative, not lab paths):

```json
[["stable/model.gguf", "old/model.gguf"], ["trial/model.gguf"]]
```

Three names, **two** distinct files. The first two already refer to the same file. Each group reports logical bytes per file, not space you can recover. Other hard links may exist outside the scan; compressed or sparse files may occupy less. Different shard numbers are not duplicates merely because sizes match.

## Decide whether sharing is safe

- Keep an independently verified backup on another device. A rollback folder containing hard links is not an independent copy.
- Verify exact content, same NTFS volume, access permissions and ownership. Only consider files every consumer treats as immutable. We kept separate generated runtime files where a rebuild could truncate them.
- A hard link adds a name for the same file. An in-place write through **any** name changes the contents for all. A replace-by-rename update may instead break sharing. Recheck after upgrades.
- For a separately approved migration, stop writers, retain originals until checks pass, and verify hashes, identities and both runtime plans. On Windows, `fsutil hardlink list` can show other names. Test rollback from independent storage before relying on it.

[Microsoft: hard links and junctions](https://learn.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions) · [Python file identity fields](https://docs.python.org/3/library/os.html#os.stat)
