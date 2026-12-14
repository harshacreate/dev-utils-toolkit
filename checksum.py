"""Print the SHA-256 checksum of a file."""
import argparse
import hashlib
import sys
from contextlib import nullcontext
from pathlib import Path

__version__ = "1.0.0"


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def calculate(path, algorithm, chunk_size, length):
    digest = hashlib.new(algorithm)
    source = nullcontext(sys.stdin.buffer) if path == Path("-") else path.open("rb")
    with source as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest(length) if length else digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(prog="checksum", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--algorithm",
        choices=sorted(hashlib.algorithms_guaranteed),
        default="sha256",
        help="hash algorithm to use (default: sha256)",
    )
    parser.add_argument(
        "--length", metavar="BYTES", type=positive_int,
        help="output length in bytes, required for shake_128 and shake_256",
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="print only the checksum, or suppress the result with --check",
    )
    parser.add_argument(
        "--check", metavar="DIGEST", help="check the file against a known checksum"
    )
    parser.add_argument(
        "--chunk-size",
        type=positive_int,
        default=65536,
        help="bytes read at a time (default: 65536)",
    )
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.algorithm in ("shake_128", "shake_256"):
        if args.length is None:
            parser.error(f"{args.algorithm} requires --length BYTES")
    elif args.length is not None:
        parser.error("--length is only valid for shake_128 and shake_256")
    try:
        calculated = calculate(args.file, args.algorithm, args.chunk_size, args.length)
    except OSError as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return 1
    if args.check is not None:
        matches = calculated.lower() == args.check.lower()
        if not args.quiet:
            print(f"{args.file}: {'OK' if matches else 'FAILED'}")
        return 0 if matches else 1
    if args.quiet:
        print(calculated)
    else:
        print(f"{calculated}  {args.file}")


if __name__ == "__main__":
    raise SystemExit(main())
