# BMT data (not in git)

Everything in this folder except this README is gitignored. BMT (Berkeley Math
Tournament) material is for personal use only and the repo is public, so it
never gets committed. It lives on the LAN host.

- `_sources/<year>/<round>-{problems,solutions}.pdf` holds the original PDFs,
  archived by `python3 -I scripts/bmt/crawl_sources.py --years 2025` from
  https://berkeley.mt/archives/. Round keys are as published that year,
  lowercase and hyphenated (`general`, `individual`, `number-theory`).
  `manifest.json` records each file's URL, size, sha256 and fetch time, plus
  the out-of-scope rows (Power, Tiebreakers) and empty cells. Rerunning only
  fetches missing files.
- `_work/<year>/` is the extraction workspace:
  - `extract.py --competition bmt` writes `crops/`, `figcrops/`, `bands/` and `draft.json`;
  - `init_review.py --competition bmt` writes `review.json`;
  - `vision.py` writes `vision/` and the `*-vision.json` review files.
- `<year>/` holds one extracted Test (`test.json` and `figures/`), in the
  MATHCOUNTS format. Its metadata is `{competition: "bmt", year, name: "BMT <year>"}`,
  with no variant.

`npm run import:bmt` imports every `<year>/test.json`.
