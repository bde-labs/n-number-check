"""Command-line entry point."""

import json
import os
import sys

from . import evaluate


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        sys.stdout.write("n-number-check: check one saved U.S. registration number\n"
                         "usage: n-number-check <file>\n")
        return 0
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        sys.stderr.write("usage: n-number-check <file>\n")
        return 2
    path = argv[0]
    try:
        mode = os.lstat(path).st_mode
        if (mode & 0o170000) == 0o120000:
            sys.stdout.write("symlink: " + json.dumps(path)[1:-1] + "\n")
            return 1
        with open(path, "rb") as source:
            data = source.read(65)
    except OSError:
        sys.stdout.write("error unreadable\n")
        return 1
    result = evaluate(data)
    sys.stdout.write(result)
    return 0 if result.startswith("n-number ") else 1


if __name__ == "__main__":
    sys.exit(main())
