import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import checksum


class ChecksumTest(unittest.TestCase):
    def test_version(self):
        output = subprocess.check_output(
            [sys.executable, "checksum.py", "--version"], text=True
        )
        self.assertEqual(output, "checksum 1.0.0\n")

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

    def test_can_choose_sha1(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_text("abc")
            output = subprocess.check_output(
                [sys.executable, "checksum.py", "--algorithm", "sha1", str(path)],
                text=True,
            )
            self.assertEqual(output.split()[0], "a9993e364706816aba3e25717850c26c9cd0d89d")

    def test_quiet_output_has_only_the_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_text("abc")
            output = subprocess.check_output(
                [sys.executable, "checksum.py", "--quiet", str(path)], text=True
            )
            self.assertEqual(
                output, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\n"
            )

    def test_explicit_dash_path_reads_the_file(self):
        script = Path("checksum.py").resolve()
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "-").write_bytes(b"abc")
            result = subprocess.run(
                [sys.executable, str(script), "./-"],
                cwd=folder,
                input=b"different input",
                capture_output=True,
                check=True,
            )
        self.assertEqual(
            result.stdout,
            b"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad  ./-\n",
        )

    def test_reads_standard_input(self):
        output = subprocess.check_output(
            [sys.executable, "checksum.py", "--quiet", "-"],
            input="abc",
            text=True,
        )
        self.assertEqual(
            output, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\n"
        )

    def test_stdin_read_error_reports_failure(self):
        with patch.object(sys, "argv", ["checksum", "-"]), patch.object(sys, "stdin") as stdin:
            stdin.buffer.read.side_effect = OSError("simulated read failure")
            with patch.object(sys, "stderr", new_callable=StringIO) as stderr:
                with self.assertRaises(SystemExit) as failure:
                    checksum.main()
        self.assertEqual(failure.exception.code, 1)
        self.assertEqual(stderr.getvalue(), "simulated read failure\n")

    def test_can_set_read_chunk_size(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_text("abc")
            output = subprocess.check_output(
                [sys.executable, "checksum.py", "--quiet", "--chunk-size", "1", str(path)],
                text=True,
            )
            self.assertEqual(
                output, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\n"
            )

    def test_rejects_zero_chunk_size(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_text("abc")
            result = subprocess.run(
                [sys.executable, "checksum.py", "--chunk-size", "0", str(path)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("must be a positive integer", result.stderr)

    def test_check_accepts_matching_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_text("abc")
            output = subprocess.check_output(
                [
                    sys.executable,
                    "checksum.py",
                    "--check",
                    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
                    str(path),
                ],
                text=True,
            )
            self.assertEqual(output, f"{path}: OK\n")

    def test_check_rejects_wrong_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_text("abc")
            result = subprocess.run(
                [sys.executable, "checksum.py", "--check", "0" * 64, str(path)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, f"{path}: FAILED\n")
