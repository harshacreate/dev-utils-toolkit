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

Use `--chunk-size` to set how many bytes are read at a time. The default is
64 KiB (65536 bytes). This example reads 1 MiB at a time and produces the same
checksum as the default.

```sh
python3 checksum.py --chunk-size 1048576 archive.zip
```

Use `--quiet` when another command needs only the digest. Use `-` to read data
from standard input. Use `./-` to hash a file named `-` in the current directory.

```sh
printf 'hello' | python3 checksum.py --quiet -
```

Check the text `hello` against its known SHA-256 checksum. To check a file, replace the final `-` with its path and use the checksum for that file. The command prints `OK` when the
values match and exits with status 1 when they do not.

```sh
printf 'hello' | python3 checksum.py --check 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824 -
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
