"""Calculate checksums for files or standard input."""
import argparse
import hashlib
import sys
from contextlib import nullcontext

__version__ = "1.0.0"


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    if number > sys.maxsize:
        raise argparse.ArgumentTypeError(f"byte count must not exceed {sys.maxsize}")
    return number


def calculate(path, algorithm, chunk_size, length):
    digest = hashlib.new(algorithm)
    if path == "-":
        stream = getattr(sys.stdin, "buffer", None)
        if stream is None:
            raise OSError("standard input is unavailable")
        source = nullcontext(stream)
    else:
        source = open(path, "rb")
    with source as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest(length) if length else digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(prog="checksum", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--algorithm",
        type=str.lower,
        choices=sorted(hashlib.algorithms_guaranteed),
        default="sha256",
        help="hash algorithm, case-insensitive (default: sha256)",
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
        "--zero", dest="terminator", action="store_const", const="\0", default="\n",
        help="end each result with a NUL byte instead of a newline",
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
    # Keep option-like filenames out of both passes of intermixed parsing.
    argv = sys.argv[1:]
    literal_files = []
    if "--" in argv:
        boundary = argv.index("--")
        literal_files = argv[boundary + 1:]
        argv = argv[:boundary]
    parser.add_argument(
        "files", metavar="FILE", nargs="*" if literal_files else "+",
        help="one or more files to hash, using - for standard input",
    )
    args = parser.parse_intermixed_args(argv)
    args.files.extend(literal_files)
    if args.check is not None and len(args.files) != 1:
        parser.error("--check requires exactly one input")
    if args.files.count("-") > 1:
        parser.error("standard input can only be read once")
    if args.algorithm in ("shake_128", "shake_256"):
        if args.length is None:
            parser.error(f"{args.algorithm} requires --length BYTES")
    elif args.length is not None:
        parser.error("--length is only valid for shake_128 and shake_256")

    status = 0
    for path in args.files:
        try:
            calculated = calculate(path, args.algorithm, args.chunk_size, args.length)
        except ValueError as error:
            parser.error(f"cannot calculate {args.algorithm}: {error}")
        except OSError as error:
            print(f"{parser.prog}: {error}", file=sys.stderr)
            status = 1
            continue
        if args.check is not None:
            matches = calculated.lower() == args.check.lower()
            if not args.quiet:
                print(f"{path}: {'OK' if matches else 'FAILED'}", end=args.terminator)
            return 0 if matches else 1
        print(calculated if args.quiet else f"{calculated}  {path}", end=args.terminator)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
