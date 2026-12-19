"""Validate one saved U.S. aircraft registration number."""


def evaluate(data: bytes) -> str:
    if len(data) > 64:
        return "error too-large\n"
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(not (48 <= byte <= 57 or 65 <= byte <= 90) for byte in data):
        return "error bad-char\n"
    if not data or data[0] != 78:
        return "error bad-prefix\n"
    symbols = data[1:]
    if not 1 <= len(symbols) <= 5:
        return "error bad-length\n"
    digits = 0
    while digits < len(symbols) and 48 <= symbols[digits] <= 57:
        digits += 1
    suffix = symbols[digits:]
    if (digits == 0 or len(suffix) > 2 or
            any(48 <= byte <= 57 for byte in suffix)):
        return "error bad-shape\n"
    if any(byte in (73, 79) for byte in suffix):
        return "error bad-letter\n"
    if symbols[0] == 48:
        return "error bad-zero\n"
    return "n-number " + data.decode("ascii") + "\n"
