Dev Utils Toolkit
=================

Dev Utils Toolkit includes a Python command that calculates file checksums. Use it to compare two copies of a file or check a download against a trusted checksum.

What it does
------------

- Calculates a SHA-256 checksum by default. Use `--algorithm` to select another supported algorithm.
- Reads files or standard input in 64 KiB chunks. Use `--chunk-size` to change the number of bytes read at a time.
- Checks a supplied digest with `--check` or prints only the digest with `--quiet`.

Run locally
-----------

The tool uses the Python 3 standard library. From the project folder, try these examples.

    python3 checksum.py README.md
    python3 checksum.py --algorithm sha512 README.md
    printf 'hello' | python3 checksum.py --quiet -

To compare a file with a known checksum, replace DIGEST with the expected value.

    python3 checksum.py --check DIGEST README.md

A match prints OK and returns exit code 0. A mismatch prints FAILED and returns exit code 1.

Tests
-----

Run the tests from the project folder.

    python3 -m unittest discover -v

The tests cover empty files, standard input, chunk sizes and matching or incorrect checksums.

[Source code](checksum.py) · [Test cases](test_checksum.py)
