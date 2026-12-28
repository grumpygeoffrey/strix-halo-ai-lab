import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import duplicates


class DuplicateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.first = self.root / 'one.gguf'
        self.first.write_bytes(b'abc')

    def test_equal_size_not_equal_content(self):
        (self.root / 'two.gguf').write_bytes(b'xyz')
        self.assertEqual(duplicates.scan(self.root)['groups'], [])

    def test_alias_and_copy(self):
        os.link(self.first, self.root / 'linked.gguf')
        self.assertEqual(duplicates.scan(self.root)['groups'], [])
        (self.root / 'second.strata').write_bytes(b'abc')
        result = duplicates.scan(self.root)
        self.assertEqual(len(result['groups']), 1)
        self.assertEqual(sorted(len(g) for g in result['groups'][0]['files']), [1, 2])
        self.assertNotIn(str(self.root), str(result))
        self.assertEqual(self.first.read_bytes(), b'abc')

    def test_skip(self):
        (self.root / 'other.txt').write_bytes(b'abc')
        (self.root / 'empty.gguf').touch()
        self.assertEqual(duplicates.scan(self.root)['groups'], [])
        with self.assertRaises(NotADirectoryError):
            duplicates.scan(self.first)

    def test_detect_change(self):
        old = duplicates.signature(self.first.lstat())
        self.first.write_bytes(b'longer')
        with self.assertRaises(OSError):
            duplicates.digest(self.first, old)

    def test_read_error(self):
        (self.root / 'copy.gguf').write_bytes(b'abc')
        with patch.object(duplicates, 'digest', side_effect=PermissionError):
            with self.assertRaises(OSError):
                duplicates.scan(self.root)
