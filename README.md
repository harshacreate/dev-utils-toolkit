# Dev Utils Toolkit

![Python 3](https://img.shields.io/badge/Python-3-blue)
![Dependencies](https://img.shields.io/badge/dependencies-standard_library-green)

Calculate a file’s SHA-256 checksum to compare downloads or detect changes between copies. The utility reads files in 64 KiB chunks and prints the digest followed by the path.

## Usage

Run from the cloned repository with Python 3.6 or later.

```sh
python3 checksum.py README.md
python3 checksum.py "/path/to/my archive.zip"
```

## Options

Choose a supported hash algorithm when a download provides a different digest.

```sh
python3 checksum.py --algorithm sha512 archive.zip
```

Use `--quiet` when another command needs only the digest. Use `-` to read data
from standard input.

```sh
printf 'hello' | python3 checksum.py --quiet -
```

Compare a file with a known SHA-256 checksum. The command prints `OK` when the
values match and exits with status 1 when they do not.

```sh
python3 checksum.py --check <expected-sha256> archive.zip
```

To check the output against a known value on macOS, hash the empty input device.

```console
$ python3 checksum.py /dev/null
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /dev/null
```

## Tests

```sh
python3 -m unittest discover
```
