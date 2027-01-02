import hashlib
import io
import subprocess
import sys
import tempfile
import unittest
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

    def test_algorithm_names_ignore_case(self):
        for name, options, expected in (
            ("Sha256", [], hashlib.sha256(b"abc").hexdigest()),
            ("SHAKE_128", ["--length", "16"], hashlib.shake_128(b"abc").hexdigest(16)),
        ):
            with self.subTest(name=name):
                result = subprocess.run(
                    [sys.executable, "checksum.py", "--algorithm", name, *options, "--quiet", "-"],
                    input=b"abc", capture_output=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.decode(), expected + "\n")

    def test_shake_accepts_output_length_in_bytes(self):
        for algorithm, expected in (
            ("shake_128", "5881092dd818bf5cf8a3ddb793fbcba7"),
            ("shake_256", "483366601360a8771c6863080cc4114d"),
        ):
            with self.subTest(algorithm=algorithm):
                output = subprocess.check_output(
                    [sys.executable, "checksum.py", "--algorithm", algorithm,
                     "--length", "16", "--quiet", "-"],
                    input="abc", text=True,
                )
                self.assertEqual(output.strip(), expected)

    def test_length_is_required_only_for_shake(self):
        for options, error in (
            (["--algorithm", "shake_128"], "requires --length"),
            (["--length", "16"], "--length is only valid"),
            (["--algorithm", "shake_256", "--length", "0"], "positive integer"),
        ):
            with self.subTest(options=options):
                result = subprocess.run(
                    [sys.executable, "checksum.py", *options, "-"],
                    input=b"", capture_output=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr.decode())
                self.assertNotIn(b"Traceback", result.stderr)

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

    def test_stdin_includes_partial_chunk_after_64_kib(self):
        data = bytes(range(256)) * 256 + b"\x00\r\n\xff"
        output = subprocess.check_output(
            [sys.executable, "checksum.py", "--quiet", "-"],
            input=data,
        )
        self.assertEqual(output.decode("ascii").strip(), hashlib.sha256(data).hexdigest())

    def test_unavailable_algorithm_fails_before_reading_input(self):
        with patch.object(sys, "argv", ["checksum.py", "--algorithm", "md5", "-"]), \
                patch.object(sys, "stdin") as stdin, \
                patch.object(sys, "stderr", new_callable=io.StringIO) as stderr, \
                patch.object(hashlib, "new", side_effect=ValueError("disabled by policy")):
            with self.assertRaises(SystemExit) as exit_error:
                checksum.main()
            self.assertEqual(exit_error.exception.code, 2)
            self.assertIn("md5", stderr.getvalue().splitlines()[-1])
            self.assertIn("disabled by policy", stderr.getvalue())
            stdin.buffer.read.assert_not_called()

    def test_unavailable_stdin_does_not_skip_remaining_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_bytes(b"abc")
            with patch.object(sys, "argv", ["checksum.py", "--quiet", "-", str(path)]), \
                    patch.object(sys, "stdin", None), \
                    patch.object(sys, "stderr", new_callable=io.StringIO) as stderr, \
                    patch.object(sys, "stdout", new_callable=io.StringIO) as stdout:
                self.assertEqual(checksum.main(), 1)
                self.assertIn("standard input", stderr.getvalue())
                expected = hashlib.sha256(b"abc").hexdigest()
                self.assertEqual(stdout.getvalue(), expected + "\n")

    def test_stdin_read_error_is_reported_without_closing_the_stream(self):
        with patch.object(sys, "argv", ["checksum.py", "-"]), \
                patch.object(sys, "stdin") as stdin, \
                patch.object(sys, "stderr", new_callable=io.StringIO) as stderr:
            stdin.buffer.read.side_effect = OSError("input unavailable")
            self.assertEqual(checksum.main(), 1)
            self.assertIn("input unavailable", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            stdin.buffer.close.assert_not_called()

    def test_invalid_file_reports_an_error_even_in_quiet_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "missing"
            result = subprocess.run(
                [sys.executable, "checksum.py", "--quiet", str(path)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn(str(path), result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_hashes_files_and_standard_input_in_order(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / "first file"
            last = Path(folder) / "last"
            first.write_bytes(b"abc")
            last.write_bytes(b"")
            output = subprocess.check_output(
                [sys.executable, "checksum.py", str(first), "-", str(last)],
                input=b"\x00\xff",
            )
            inputs = [(first, b"abc"), ("-", b"\x00\xff"), (last, b"")]
            self.assertEqual(output.decode().splitlines(), [
                f"{hashlib.sha256(data).hexdigest()}  {path}" for path, data in inputs
            ])

    def test_explicit_dash_file_and_stdin_are_distinct(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "-").write_bytes(b"file")
            result = subprocess.run(
                [sys.executable, str(Path("checksum.py").resolve()), "./-", "-"],
                cwd=folder, input=b"pipe", capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.decode().splitlines(), [
                f"{hashlib.sha256(b'file').hexdigest()}  ./-",
                f"{hashlib.sha256(b'pipe').hexdigest()}  -",
            ])

    def test_options_between_inputs_preserve_order(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "first"
            path.write_bytes(b"abc")
            result = subprocess.run(
                [sys.executable, "checksum.py", str(path), "--quiet", "-"],
                input=b"xyz", capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.decode().splitlines(), [
                hashlib.sha256(data).hexdigest() for data in (b"abc", b"xyz")
            ])

    def test_options_before_separator_apply_to_literal_files(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "--version").write_bytes(b"file")
            result = subprocess.run(
                [sys.executable, str(Path("checksum.py").resolve()),
                 "-", "--quiet", "--", "--version"],
                cwd=folder, input=b"pipe", capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.decode().splitlines(), [
                hashlib.sha256(data).hexdigest() for data in (b"pipe", b"file")
            ])

    def test_double_dash_keeps_option_like_filename_literal(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "--quiet").write_bytes(b"abc")
            output = subprocess.check_output(
                [sys.executable, str(Path("checksum.py").resolve()), "--", "--quiet"],
                cwd=folder,
                text=True,
            )
            self.assertEqual(output, f"{hashlib.sha256(b'abc').hexdigest()}  --quiet\n")

    @unittest.skipIf(sys.platform == "win32", "Windows forbids newlines in filenames")
    def test_zero_delimits_paths_with_newlines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "two\nlines"
            path.write_bytes(b"abc")
            output = subprocess.check_output(
                [sys.executable, "checksum.py", "--zero", str(path), "-"], input=b"",
            )
            first = hashlib.sha256(b"abc").hexdigest()
            last = hashlib.sha256(b"").hexdigest()
            self.assertEqual(output, f"{first}  {path}\0{last}  -\0".encode())

    def test_zero_works_with_quiet_and_check(self):
        digest = hashlib.sha256(b"abc").hexdigest()
        for options, expected in (
            (["--quiet"], digest.encode() + b"\0"),
            (["--check", digest], b"-: OK\0"),
            (["--quiet", "--check", digest], b""),
        ):
            with self.subTest(options=options):
                output = subprocess.check_output(
                    [sys.executable, "checksum.py", "--zero", *options, "-"], input=b"abc",
                )
                self.assertEqual(output, expected)

    def test_batch_continues_after_a_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing"
            valid = Path(folder) / "valid"
            valid.write_bytes(b"abc")
            result = subprocess.run(
                [sys.executable, "checksum.py", "--quiet", str(missing), str(valid)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn(str(missing), result.stderr)
            self.assertEqual(result.stdout, hashlib.sha256(b"abc").hexdigest() + "\n")

    def test_rejects_ambiguous_inputs_before_reading(self):
        for args, message in [
            (["--check", "abc", "first", "second"], "--check requires exactly one input"),
            (["-", "-"], "standard input can only be read once"),
        ]:
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "checksum.py", *args],
                    input="", capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, "")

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

    def test_rejects_byte_counts_larger_than_the_platform_supports(self):
        for options in (["--chunk-size"], ["--algorithm", "shake_128", "--length"]):
            with self.subTest(options=options):
                result = subprocess.run(
                    [sys.executable, "checksum.py", *options, str(sys.maxsize + 1), "-"],
                    input=b"abc", capture_output=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(options[-1].encode(), result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(result.stdout, b"")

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

    def test_quiet_check_reports_match_and_mismatch_by_exit_status(self):
        valid = "BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD"
        for digest, expected_status in ((valid, 0), ("0" * 64, 1)):
            with self.subTest(expected_status=expected_status):
                result = subprocess.run(
                    [sys.executable, "checksum.py", "--quiet", "--check", digest, "-"],
                    input=b"abc", capture_output=True,
                )
                self.assertEqual(result.returncode, expected_status)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"")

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
