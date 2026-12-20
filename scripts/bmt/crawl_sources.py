"""Archive BMT's short-answer Round PDFs from the official archive.

Usage (stdlib only):

    python3 -I scripts/bmt/crawl_sources.py [--years 2012-2025] [--out crawled_data/bmt/_sources]

For each year it reads https://berkeley.mt/archives/bmt-<year>/, whose table
lists each Round with a Problems PDF and a Solutions PDF (an answer key in
2014-2017). File names change by era, so the table, not the names, says
what each file is (#51). Files are saved as <year>/<round>-problems.pdf and
<year>/<round>-solutions.pdf, with the Round key as published that year,
lowercase and hyphenated (individual, general, number-theory) (#53).

Out of scope and not fetched: Power, Tiebreakers, results and other
non-problem materials. <out>/manifest.json records each file's URL, size,
sha256 and fetch time, plus the rows skipped and the empty cells. A rerun
only fetches files that are missing. BMT material is for personal use only
and the repo is public: everything under crawled_data/bmt/ is gitignored.
"""

import argparse
import hashlib
import html
import json
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://berkeley.mt/archives/bmt-{year}/"
USER_AGENT = "Mozilla/5.0 (compatible; personal-study-archiver)"
DELAY = 1.5
OUT_OF_SCOPE = re.compile(r"power|tiebreak|tie-break|results|schedule|roster", re.I)
MATERIALS = ("problems", "solutions")


def fetch(url, attempts=4):
    """The archive is slow at times (60 s reads time out): retry with backoff."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except (TimeoutError, OSError):
            if i == attempts - 1:
                raise
            time.sleep(DELAY * 4 ** i)


def round_key(name):
    """'Number Theory' -> 'number-theory'; 'Individual Round' -> 'individual'."""
    name = re.sub(r"\b(round|test)\b", "", html.unescape(name), flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_table(page):
    """-> [(round name, {problems: href or None, solutions: href or None})] from
    the first table whose header names Problems and Solutions columns."""
    for table in re.findall(r"<table.*?</table>", page, re.S | re.I):
        heads = [re.sub(r"<[^>]+>|\s+", " ", h).strip().lower()
                 for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S | re.I)]
        cols = {m: next((i for i, h in enumerate(heads) if m in h), None) for m in MATERIALS}
        if None in cols.values():
            continue
        rows = []
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S | re.I):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)
            if len(cells) <= max(cols.values()):
                continue
            name = re.sub(r"<[^>]+>|\s+", " ", cells[0]).strip()
            links = {}
            for m, i in cols.items():
                href = re.search(r'href="([^"]+)"', cells[i])
                links[m] = html.unescape(href.group(1)) if href else None
            rows.append((name, links))
        return rows
    return []


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--years", default="2012-2025", help="e.g. 2025 or 2018-2025")
    ap.add_argument("--out", default=str(ROOT / "crawled_data" / "bmt" / "_sources"))
    args = ap.parse_args()
    lo, _, hi = args.years.partition("-")
    years = range(int(lo), int(hi or lo) + 1)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    mpath = out / "manifest.json"
    manifest = json.loads(mpath.read_text()) if mpath.exists() else {}
    files = {f["path"]: f for f in manifest.get("files", [])}
    skipped = {(s["year"], s["round"]): s for s in manifest.get("skipped", [])}
    empty = {(e["year"], e["round"], e["material"]): e for e in manifest.get("empty", [])}

    def save():
        mpath.write_text(json.dumps({
            "source": "https://berkeley.mt/archives/",
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "files": sorted(files.values(), key=lambda f: f["path"]),
            "skipped": sorted(skipped.values(), key=lambda s: (s["year"], s["round"])),
            "empty": sorted(empty.values(), key=lambda e: (e["year"], e["round"], e["material"])),
        }, indent=1, ensure_ascii=False) + "\n")

    for year in years:
        url = BASE.format(year=year)
        try:
            rows = parse_table(fetch(url).decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001 - report and go on to the next year
            print(f"{year}: page failed: {e}")
            continue
        time.sleep(DELAY)
        if not rows:
            print(f"{year}: no Round table found")
            continue
        for name, links in rows:
            key = round_key(name)
            if OUT_OF_SCOPE.search(name):
                skipped[(year, key)] = {"year": year, "round": key, "label": name, "reason": "out of scope"}
                continue
            for m in MATERIALS:
                if not links[m]:
                    empty[(year, key, m)] = {"year": year, "round": key, "material": m}
                    continue
                rel = f"{year}/{key}-{m}.pdf"
                if rel in files and (out / rel).exists():
                    continue
                src = urllib.request.urljoin(url, links[m])
                try:
                    data = fetch(src)
                except Exception as e:  # noqa: BLE001
                    print(f"{rel}: failed: {e}")
                    continue
                finally:
                    time.sleep(DELAY)
                if not data.startswith(b"%PDF"):
                    print(f"{rel}: not a PDF, skipped")
                    continue
                (out / rel).parent.mkdir(parents=True, exist_ok=True)
                (out / rel).write_bytes(data)
                files[rel] = {"path": rel, "year": year, "round": key, "label": name, "material": m,
                              "url": src, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                              "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                print(f"{rel}: {len(data)} bytes")
                save()
        save()
    save()
    print(f"{len(files)} files, {len(skipped)} rows skipped, {len(empty)} empty cells -> {mpath}")


if __name__ == "__main__":
    main()
