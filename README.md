Dev Utils Toolkit
=================

Dev Utils Toolkit includes a Python command that calculates file checksums. Use it to compare two copies of a file or check a download against a trusted checksum.

What it does
------------

- Calculates a SHA-256 checksum by default. Use `--algorithm` to select another supported algorithm. Names are case-insensitive.
- Reads files or standard input in 64 KiB chunks. Use `--chunk-size` to change the number of bytes read at a time.
- Prints only the digest with `--quiet`. Combine it with `--check` to verify silently.

Run locally
-----------

The tool uses the Python 3 standard library. From the project folder, try these examples.

    python3 checksum.py README.md checksum.py
    python3 checksum.py --algorithm sha512 README.md
    printf 'hello' | python3 checksum.py --quiet -

Options can appear between file names and apply to the entire batch.

    python3 checksum.py README.md --quiet checksum.py

Results appear in input order. Use a bare `-` once to read standard input.
Use `./-` for a file named `-` in the current directory. This example reads the file first, then the piped text.

    printf 'hello' | python3 checksum.py ./- -

Put `--` before any filenames that look like options. In this example, `--quiet` applies to both files and `-notes.txt` is a filename.

    python3 checksum.py README.md --quiet -- -notes.txt

To hash all matching files in the current directory, start the wildcard pattern with `./`.
The shell then passes a name like `-sample.py` as `./-sample.py`, so the tool treats it as a file.

    python3 checksum.py ./*.py

A bare `-` still reads standard input after `--`. If a file cannot be read or standard input is unavailable, the command reports the error on standard error, processes the remaining files and exits with status 1.

Read batch results in Bash
--------------------------

A filename can contain a newline. Use `--zero` to end each record with a NUL byte so a script can tell where the filename ends.
This Bash loop reads one complete record at a time and prints it in shell-escaped form.

    set -o pipefail
    python3 checksum.py --algorithm SHA256 --zero README.md checksum.py |
        while IFS= read -r -d '' record; do
            printf '%q\n' "$record"
        done

`pipefail` preserves a nonzero exit status if a checksum input cannot be read, even when the loop succeeds.
Without it, Bash reports only the loop's exit status, which can hide a read error.

`--zero` also applies to `--quiet` digests and `--check` results. A silent check with `--quiet --check` still prints nothing on standard output.

SHAKE output length
-------------------

For `shake_128` and `shake_256`, set `--length` to the number of output bytes.
This example requests 16 bytes and prints 32 hexadecimal digits.

    printf 'abc' | python3 checksum.py --algorithm shake_128 --length 16 --quiet -

Expected output is `5881092dd818bf5cf8a3ddb793fbcba7`.

To verify a SHAKE digest, divide the number of hexadecimal digits by two to get
the byte count for `--length`. For this 32-digit digest, use `--length 16`.

    printf 'abc' | python3 checksum.py --algorithm shake_128 --length 16 --check 5881092dd818bf5cf8a3ddb793fbcba7 -

This prints `-: OK`. Changing the length to 32 requests twice as many bytes, so
the check prints `-: FAILED`. For fixed-length algorithms, omit `--length`.

Verify one input
----------------

Use `--check` with one file or standard input. For a download, replace DIGEST with the trusted checksum from the publisher.

    python3 checksum.py --check DIGEST README.md

To verify the three bytes `abc` from standard input, use their SHA-256 digest.

    printf 'abc' | python3 checksum.py --check ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad -

This prints `-: OK`. Try `printf 'abc\n'` in the same command to see `-: FAILED`.
The trailing newline changes the input by one byte.

To detect later changes, save the current digest and compare it with the same file after editing.

    digest=$(python3 checksum.py --quiet README.md)
    python3 checksum.py --quiet --check "$digest" README.md

A match prints `OK` and a mismatch prints `FAILED` unless you use `--quiet`.
The exit code is 0 for success, 1 for a mismatch or read error, and 2 for invalid arguments.

Compare two copies
------------------

To check a backup, calculate the digest of the original file and verify the copy against it.
The `&&` skips the check if the original cannot be read.

    digest=$(python3 checksum.py --quiet original.zip) &&
        python3 checksum.py --check "$digest" backup.zip

Trust the expected checksum
---------------------------

Get the expected checksum from the publisher's official HTTPS website or a verified release manifest.
A matching checksum confirms that the file matches that digest; it does not establish who published the file or whether it is safe to run.
If the file and its checksum both come from an untrusted source, a successful check is not evidence of authenticity.

Tests
-----

Run the tests from the project folder.

    python3 -m unittest discover -v

The tests cover batch processing, standard input, read errors, chunk sizes, NUL-terminated records, SHAKE lengths and digest verification.

[Source code](checksum.py) · [Test cases](test_checksum.py)
