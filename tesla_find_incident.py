"""Find encrypted Tesla dashcam recordings by the timestamp stored inside them.

Reads only the first 8,192 bytes of each .mp4 file. Nothing is modified,
decrypted or uploaded.

    python tesla_find_incident.py
    python tesla_find_incident.py "D:\\Recovered" --start "2026-01-31 18:00" --end "2026-01-31 18:20"
"""
import argparse
import csv
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

HEADER_SIZE = 8192               # two 4,096-byte header pages
PAGE_SIZE = slice(20, 24)        # always 00 00 10 00 (4,096)
VIN = slice(0x1045, 0x1056)      # 17 characters, only used to validate the header
TIMESTAMP = slice(0x1056, 0x105E)  # Unix time, 8 bytes, big-endian

TIME_FORMATS = ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S")


def read_timestamp(path):
    """Return the UTC time stored in an encrypted recording, or raise ValueError."""
    with path.open("rb") as f:
        h = f.read(HEADER_SIZE)
    if (
        len(h) < HEADER_SIZE
        or h[PAGE_SIZE] != b"\x00\x00\x10\x00"
        or not re.fullmatch(rb"[A-HJ-NPR-Z0-9]{17}", h[VIN])
    ):
        raise ValueError("Unrecognized header")
    t = datetime.fromtimestamp(int.from_bytes(h[TIMESTAMP], "big"), timezone.utc)
    if not 2020 <= t.year <= 2035:
        raise ValueError("Invalid timestamp")
    return t


def parse_time(text):
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"'{text}' is not in the format YYYY-MM-DD HH:MM")


def parse_offset(text):
    m = re.fullmatch(r"([+-]?)(\d{1,2})(?::([0-5]\d))?", text.strip())
    if not m or int(m[2]) > 14:
        raise argparse.ArgumentTypeError(f"'{text}' is not a UTC offset like +2, -5 or +05:30")
    offset = timedelta(hours=int(m[2]), minutes=int(m[3] or 0))
    return timezone(-offset if m[1] == "-" else offset)


def ask_time(prompt):
    while True:
        text = input(prompt).strip()
        if not text:
            return None
        try:
            return parse_time(text)
        except argparse.ArgumentTypeError as e:
            print(e)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Embedded timestamp", "UTC offset", "Recovered file", "Size (bytes)"])
        for t, name, size in rows:
            w.writerow([t.strftime("%Y-%m-%d %H:%M:%S"), t.strftime("%z"), name, size])


def main():
    ap = argparse.ArgumentParser(
        description="Find encrypted Tesla dashcam recordings by their embedded timestamp."
    )
    ap.add_argument("folder", nargs="?", help="folder with the recovered, still encrypted .mp4 files")
    ap.add_argument("--start", type=parse_time, metavar="TIME", help='"YYYY-MM-DD HH:MM"')
    ap.add_argument("--end", type=parse_time, metavar="TIME", help='"YYYY-MM-DD HH:MM"')
    ap.add_argument("--utc-offset", type=parse_offset, metavar="OFFSET",
                    help="for example --utc-offset=-5 (default: this computer's time zone)")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent, metavar="FOLDER",
                    help="where to save the CSV reports (default: next to this script)")
    args = ap.parse_args()

    start, end = args.start, args.end
    if args.folder is None:
        args.folder = input("Paste the path to your recovered encrypted videos: ")
        if start is None and end is None:
            print("\nTime range to look for, as YYYY-MM-DD HH:MM. Press Enter to skip.")
            start = ask_time("From: ")
            end = ask_time("To:   ")

    folder = Path(args.folder.strip().strip('"'))
    if not args.folder.strip() or not folder.is_dir():
        raise SystemExit("Folder not found.")

    # astimezone(None) uses the computer's time zone, including daylight saving time.
    tz = args.utc_offset
    if start:
        start = start.replace(tzinfo=tz) if tz else start.astimezone()
    if end:
        end = end.replace(tzinfo=tz) if tz else end.astimezone()
    if start and end and end < start:
        raise SystemExit("The end time is before the start time.")

    rows = []
    invalid = 0
    for p in folder.rglob("*"):
        if p.suffix.lower() != ".mp4" or not p.is_file():
            continue
        try:
            t = read_timestamp(p)
            rows.append((t.astimezone(tz), str(p.relative_to(folder)), p.stat().st_size))
        except (OSError, ValueError, OverflowError):
            invalid += 1
    rows.sort()

    matches = [r for r in rows if (not start or r[0] >= start) and (not end or r[0] <= end)]
    filtered = bool(start or end)

    reports = [("all_recordings.csv", rows)]
    if filtered:
        reports.append(("incident_candidates.csv", matches))
    try:
        args.out.mkdir(parents=True, exist_ok=True)
        for name, data in reports:
            write_csv(args.out / name, data)
    except OSError as e:
        raise SystemExit(f"Could not save the report: {e}\nIf it is open in Excel, close it and try again.")

    summary = f"\nValid headers: {len(rows)}; skipped: {invalid}"
    if filtered:
        print(f"{summary}; incident candidates: {len(matches)}")
        for t, name, size in matches:
            print(t.strftime("%Y-%m-%d %H:%M:%S"), name, f"{size / 1e6:.1f} MB")
    else:
        print(summary)
        if rows:
            print(f"Recordings from {rows[0][0]:%Y-%m-%d %H:%M:%S} to {rows[-1][0]:%Y-%m-%d %H:%M:%S}")
    print("\nSaved: " + ", ".join(name for name, _ in reports) + f"\nin {args.out.resolve()}")


if __name__ == "__main__":
    main()
