import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ChecksumTest(unittest.TestCase):
    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty file"
            path.touch()
            output = subprocess.check_output(
                [sys.executable, "checksum.py", str(path)], text=True
            )
            self.assertEqual(output.split()[0],
                             "e3b0c44298fc1c149afbf4c8996fb924"
                             "27ae41e4649b934ca495991b7852b855")
