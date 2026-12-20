"""Competition profiles for the shared pipeline stages (#53).

The scripts in scripts/mathcounts/ (extract.py, init_review.py, vision.py,
build_test.py) serve every Competition. What differs is held here: where
Problem anchors sit, the Round order and the Round formats. MATHCOUNTS keeps
its constants in the stages themselves; this module adds BMT's.
"""

import math
import re

# --------------------------------------------------------------------------
# BMT (Berkeley Math Tournament), #51 #52 #53 #55

BMT = {
    "competition": "bmt",
    "name": "BMT",
    # anchors: an "N." line at the left margin, CMR10 10.9 pt (10.0 in 2012), x 66-85 pt
    "anchor_max_x": 90,
    "anchor_min_size": 9.5,
    # page content between the running-header rule and the footer rule (US Letter, pt)
    "content_top": 52,
    "content_bottom": 737,
}

# Round order in a Test and in the viewer: General / Individual, the Focus
# subjects alphabetically, Team, Guts (#53).
BMT_FOCUS = ["algebra", "analysis", "calculus", "combinatorics", "discrete", "geometry", "number-theory"]
BMT_ROUND_ORDER = ["general", "individual"] + BMT_FOCUS + ["team", "tournament", "guts"]

# Round formats: Competition defaults for the 2020-2025 era (#52). Earlier
# Tests carry their own full rounds block, written by hand into review.json.
BMT_FORMATS = {
    "general": {"problem_count": 25, "time_limit_seconds": 5400, "time_limit_scope": "round",
                "calculator": False, "team": False},
    "focus": {"problem_count": 10, "time_limit_seconds": 3600, "time_limit_scope": "round",
              "calculator": False, "team": False},
    "guts": {"problem_count": 27, "time_limit_seconds": 4500, "time_limit_scope": "round",
             "group_size": 3, "groups": 9, "calculator": False, "team": True},
}
GUTS_MINUTES = {2020: 60, 2021: 60}  # 75 from 2022 (#52)

# Guts points per Problem by set (#55): Set 8 is 20 points to 2022, 21 after.
GUTS_POINTS = [10, 11, 12, 13, 14, 16, 18, None, 25]


def bmt_round_format(round_key, year):
    if round_key in ("general", "individual"):
        return dict(BMT_FORMATS["general"])
    if round_key == "guts":
        f = dict(BMT_FORMATS["guts"])
        f["time_limit_seconds"] = 60 * GUTS_MINUTES.get(year, 75)
        return f
    if round_key in BMT_FOCUS:
        return dict(BMT_FORMATS["focus"])
    return None


def guts_points(year, number):
    """Points for Guts Problem `number` (1-27), from the set it is in."""
    s = math.ceil(number / 3)
    if s == 8:
        return 20 if year <= 2022 else 21
    return GUTS_POINTS[s - 1]


def answer_kind(round_key, number, overrides=None):
    """exact (default), estimation (Guts Set 9) or open, with review.json overrides (#55)."""
    key = f"{round_key}-{number:02d}"
    if overrides and key in overrides:
        return overrides[key]
    if round_key == "guts" and number >= 25:
        return "estimation"
    return "exact"


def bmt_round_rank(round_key):
    return BMT_ROUND_ORDER.index(round_key) if round_key in BMT_ROUND_ORDER else len(BMT_ROUND_ORDER)


ROUND_KEY = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
