import argparse
from pathlib import Path


def check_fit(path, limit):
    base = 0
    highest = None
    eof = False

    for number, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if eof or not line.startswith(":"):
            raise ValueError(f"line {number}: unexpected record")
        record = bytes.fromhex(line[1:])
        if len(record) < 5 or len(record) != record[0] + 5 or sum(record) % 256:
            raise ValueError(f"line {number}: invalid record length or checksum")

        count = record[0]
        offset = int.from_bytes(record[1:3], "big")
        kind = record[3]
        payload = record[4:-1]

        if kind == 0:
            if count:
                start = base + offset
                end = start + count - 1
                if end >= limit:
                    raise ValueError(
                        f"line {number}: data at 0x{start:X}–0x{end:X} "
                        f"reaches reserved flash at 0x{limit:X}"
                    )
                highest = end if highest is None else max(highest, end)
            continue

        expected_lengths = {1: 0, 2: 2, 3: 4, 4: 2, 5: 4}
        if offset or expected_lengths.get(kind) != count:
            raise ValueError(f"line {number}: invalid record type or fields")
        if kind == 1:
            eof = True
        elif kind in (2, 4):
            base = int.from_bytes(payload, "big") << (4 if kind == 2 else 16)

    if not eof or highest is None:
        raise ValueError("HEX file is missing data or an end-of-file record")
    print(f"Fit check passed. Last byte 0x{highest:X}, reserved flash starts at 0x{limit:X}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("hex_file", type=Path)
    parser.add_argument("--spage", required=True, type=lambda value: int(value, 0))
    args = parser.parse_args()
    try:
        check_fit(args.hex_file, args.spage)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Fit check failed: {error}\n")
