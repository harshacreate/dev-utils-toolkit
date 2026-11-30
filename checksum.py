"""Print the SHA-256 checksum of a file."""
import argparse
import hashlib
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256()
    try:
        with args.file.open("rb") as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                digest.update(chunk)
    except OSError as error:
        parser.exit(1, f"{error}\n")
    print(f"{digest.hexdigest()}  {args.file}")


if __name__ == "__main__":
    main()
