import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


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

    def test_reads_standard_input(self):
        output = subprocess.check_output(
            [sys.executable, "checksum.py", "--quiet", "-"],
            input="abc",
            text=True,
        )
        self.assertEqual(
            output, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\n"
        )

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

    def test_check_accepts_uppercase_digest_for_stdin(self):
        digest = "BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD"
        output = subprocess.check_output(
            [sys.executable, "checksum.py", "--check", digest, "-"],
            input=b"abc",
        )
        self.assertEqual(output, b"-: OK\n")

    def test_check_rejects_empty_digest(self):
        result = subprocess.run(
            [sys.executable, "checksum.py", "--check", "", "-"],
            input=b"abc",
            capture_output=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"-: FAILED\n")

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

    def test_shake_algorithms_are_usage_errors(self):
        for algorithm in ("shake_128", "shake_256"):
            for source in ("README.md", "-"):
                with self.subTest(algorithm=algorithm, source=source):
                    result = subprocess.run(
                        [sys.executable, "checksum.py", "--algorithm", algorithm, source],
                        input="abc", capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("invalid choice", result.stderr)
                    self.assertIn(algorithm, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(result.stdout, "")

    def test_help_lists_only_fixed_length_algorithms(self):
        output = subprocess.check_output(
            [sys.executable, "checksum.py", "--help"], text=True
        )
        self.assertNotIn("shake_128", output)
        self.assertNotIn("shake_256", output)
        self.assertIn("sha256", output)
        self.assertIn("sha512", output)

    def test_all_guaranteed_fixed_length_algorithms_work(self):
        for algorithm in sorted(hashlib.algorithms_guaranteed - {"shake_128", "shake_256"}):
            with self.subTest(algorithm=algorithm):
                output = subprocess.check_output(
                    [sys.executable, "checksum.py", "--algorithm", algorithm, "--quiet", "-"],
                    input="abc", text=True,
                )
                self.assertEqual(output, hashlib.new(algorithm, b"abc").hexdigest() + "\n")
