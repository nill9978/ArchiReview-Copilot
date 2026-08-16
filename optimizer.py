from __future__ import annotations
import random
from io import BytesIO

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ZONE_COLORS = {
    "public": "#dbeafe",
    "semi-public": "#fde68a",
    "community": "#bbf7d0",
    "private": "#fecaca",
    "semi-private": "#e9d5ff",
    "staff": "#e5e7eb",
    "service": "#f5d0fe",
    "clinical": "#ddd6fe",
    "restricted": "#fbcfe8",
}
CORRIDOR = "#fff4bf"
GARDEN = "#d9f99d"
PRODUCTIVE = "#bef264"
WALL = "#111827"

def _rid(room):
    return str(room.get("id", ""))

def _zone(room):
    return str(room.get("zone", "")).lower()

def _is_outdoor(room):
    return str(room.get("type", "")).lower() == "outdoor"

def _pair(a, b):
    return tuple(sorted((str(a), str(b))))

def _sev(value):
    value = str(value or "Medium").lower()
    return 3.0 if value == "high" else 2.0 if value == "medium" else 1.0

def _required(project):
    out = {}
    for item in project.get("constraints", {}).get("required_adjacencies", []) or []:
        pair = item.get("rooms", [])
        if len(pair) == 2:
            out[_pair(pair[0], pair[1])] = _sev(item.get("severity"))
    return out

def _avoid(project):
    out = {}
    for item in project.get("constraints", {}).get("avoid_adjacencies", []) or []:
        pair = item.get("rooms", [])
        if len(pair) == 2:
            out[_pair(pair[0], pair[1])] = _sev(item.get("severity"))
    return out

def _split(seq):
    n = len(seq)
    base, rem = divmod(n, 4)
    counts = [base + (1 if i < rem else 0) for i in range(4)]
    sides, start = {}, 0
    for side, count in zip(["top", "right", "bottom", "left"], counts):
        sides[side] = seq[start:start+count]
        start += count
    return sides

def _neighbors(sides):
    pairs = set()
    order = ["top", "right", "bottom", "left"]
    for side in order:
        rooms = sides[side]
        for a, b in zip(rooms[:-1], rooms[1:]):
            pairs.add(_pair(_rid(a), _rid(b)))
    corner_defs = [
        ("top", -1, "right", 0),
        ("right", -1, "bottom", 0),
        ("bottom", -1, "left", 0),
        ("left", -1, "top", 0),
    ]
    for s1, i1, s2, i2 in corner_defs:
        if sides[s1] and sides[s2]:
            pairs.add(_pair(_rid(sides[s1][i1]), _rid(sides[s2][i2])))
    return pairs

def _prefs(room):
    z = _zone(room)
    rid = _rid(room)
    p = {"top": 0.0, "right": 0.0, "bottom": 0.0, "left": 0.0}
    if z in {"public", "semi-public", "community"}:
        p["top"] += 2.0
        p["left"] += 1.0
    if z in {"private", "semi-private", "clinical"}:
        p["bottom"] += 2.0
    if z in {"service", "restricted"}:
        p["right"] += 2.0
    if z == "staff":
        p["left"] += 2.0
    if rid == "ENT":
        p["left"] += 4.0
    if rid == "WORK":
        p["top"] += 3.0
    if rid == "NUR":
        p["left"] += 2.0
        p["bottom"] += 1.0
    return p

def _coords(sides):
    coords = {}
    for side, rooms in sides.items():
        n = max(len(rooms), 1)
        for i, room in enumerate(rooms):
            t = (i + 0.5) / n
            if side == "top":
                xy = (t, 1.0)
            elif side == "right":
                xy = (1.0, 1.0-t)
            elif side == "bottom":
                xy = (1.0-t, 0.0)
            else:
                xy = (0.0, t)
            coords[_rid(room)] = xy
    return coords

def _perimeter_t(p):
    x, y = p
    eps = 1e-8
    if abs(y-1.0) < eps:
        return x
    if abs(x-1.0) < eps:
        return 1.0 + (1.0-y)
    if abs(y) < eps:
        return 2.0 + (1.0-x)
    return 3.0 + y

def _ring_distance(a, b):
    ta, tb = _perimeter_t(a), _perimeter_t(b)
    d = abs(ta-tb)
    return min(d, 4.0-d) * 10.0  # 40 m schematic perimeter

def score_candidate(project, sides, weights):
    req = _required(project)
    avoid = _avoid(project)
    neighbors = _neighbors(sides)
    coords = _coords(sides)

    req_total = sum(req.values()) or 1.0
    req_hit = sum(w for pair, w in req.items() if pair in neighbors)
    adjacency = 100.0 * req_hit / req_total

    avoid_total = sum(avoid.values()) or 1.0
    avoid_bad = sum(w for pair, w in avoid.items() if pair in neighbors)
    privacy = max(0.0, 100.0 * (1.0 - avoid_bad / avoid_total))

    pref_raw = 0.0
    pref_max = 0.0
    for side, rooms in sides.items():
        for room in rooms:
            p = _prefs(room)
            pref_raw += p[side]
            pref_max += max(p.values()) if p else 0.0
    zoning = 100.0 * pref_raw / pref_max if pref_max else 100.0

    # Evidence-informed active landscape proxy:
    # prefer Community Workshop on top or right edge, closest to productive garden sub-zone.
    social = 100.0
    if "WORK" in coords:
        x, y = coords["WORK"]
        dist = min(abs(1.0-y), abs(1.0-x))
        social = max(0.0, 100.0 * (1.0-dist))

    resident = _ring_distance(coords["ENT"], coords["LOUNGE"]) if "ENT" in coords and "LOUNGE" in coords else None
    staff = _ring_distance(coords["NUR"], coords["PRIV"]) if "NUR" in coords and "PRIV" in coords else None
    path_values = [v for v in [resident, staff] if v is not None]
    avg_path = sum(path_values)/len(path_values) if path_values else 0.0
    circulation = max(0.0, 100.0 - 3.0*avg_path)

    daylight = 100.0  # courtyard-edge proxy

    criteria = {
        "Adjacency": adjacency,
        "Privacy": privacy,
        "Zoning": zoning,
        "Social": social,
        "Circulation": circulation,
        "Daylight": daylight,
    }
    denom = sum(weights.values()) or 1.0
    total = sum(criteria[k] * weights.get(k, 0.0) for k in criteria) / denom

    return {
        "score": round(total, 2),
        "criteria": {k: round(v, 1) for k, v in criteria.items()},
        "resident_path_m": None if resident is None else round(resident, 1),
        "staff_path_m": None if staff is None else round(staff, 1),
        "sides": sides,
    }

def optimize_courtyard(project, n_candidates=120, weights=None, seed=27):
    if weights is None:
        weights = {
            "Adjacency": 9.0,
            "Privacy": 9.0,
            "Zoning": 7.0,
            "Social": 8.0,
            "Circulation": 7.0,
            "Daylight": 5.0,
        }

    indoor = [r for r in project.get("rooms", []) if not _is_outdoor(r)]
    rng = random.Random(seed)
    seen = set()
    candidates = []

    # zoning-informed seed
    seed_order = sorted(
        indoor,
        key=lambda r: (
            0 if _rid(r) in {"LOUNGE", "DIN", "WORK"} else
            1 if _rid(r) in {"SERV", "WC"} else
            2 if _rid(r) in {"PRIV", "CLIN"} else
            3,
            _rid(r),
        ),
    )
    orderings = [seed_order]

    while len(orderings) < n_candidates:
        seq = indoor[:]
        rng.shuffle(seq)
        orderings.append(seq)

    for seq in orderings:
        key = tuple(_rid(r) for r in seq)
        if key in seen:
            continue
        seen.add(key)
        sides = _split(seq)
        candidates.append(score_candidate(project, sides, weights))

    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates

def _draw_room(ax, x, y, w, h, room):
    color = ZONE_COLORS.get(_zone(room), "#ffffff")
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=WALL, linewidth=1.3))
    name = str(room.get("name", room.get("id", "")))
    area = float(room.get("area", 0) or 0)
    ax.text(x+w/2, y+h/2, f"{name}\n{area:.0f} m²",
            ha="center", va="center", fontsize=7, wrap=True)

def draw_candidate(project, candidate, title="Optimized Courtyard"):
    sides = candidate["sides"]
    fig, ax = plt.subplots(figsize=(11, 8))
    x0, y0 = 5.0, 5.0
    ring_w, ring_h = 20.0, 15.0
    corr = 1.5

    # corridor ring
    ax.add_patch(Rectangle((x0, y0), ring_w, corr, facecolor=CORRIDOR, edgecolor=WALL, linewidth=1.1))
    ax.add_patch(Rectangle((x0, y0+ring_h-corr), ring_w, corr, facecolor=CORRIDOR, edgecolor=WALL, linewidth=1.1))
    ax.add_patch(Rectangle((x0, y0+corr), corr, ring_h-2*corr, facecolor=CORRIDOR, edgecolor=WALL, linewidth=1.1))
    ax.add_patch(Rectangle((x0+ring_w-corr, y0+corr), corr, ring_h-2*corr, facecolor=CORRIDOR, edgecolor=WALL, linewidth=1.1))

    # integrated garden
    ix, iy = x0+corr, y0+corr
    iw, ih = ring_w-2*corr, ring_h-2*corr
    pw = iw*0.30
    ax.add_patch(Rectangle((ix, iy), iw-pw, ih, facecolor=GARDEN, edgecolor="#4d7c0f", linewidth=1.7))
    ax.add_patch(Rectangle((ix+iw-pw, iy), pw, ih, facecolor=PRODUCTIVE, edgecolor="#4d7c0f", linewidth=1.7, linestyle="--"))
    ax.text(ix+(iw-pw)/2, iy+ih/2, "Shared Garden", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.text(ix+iw-pw/2, iy+ih/2, "Productive\nGarden", ha="center", va="center", fontsize=9, fontweight="bold")

    top = sides["top"]
    if top:
        seg = ring_w/len(top)
        for i, room in enumerate(top):
            _draw_room(ax, x0+i*seg, y0+ring_h, seg, 4.0, room)

    bottom = sides["bottom"]
    if bottom:
        seg = ring_w/len(bottom)
        for i, room in enumerate(bottom):
            _draw_room(ax, x0+i*seg, y0-4.0, seg, 4.0, room)

    left = sides["left"]
    if left:
        seg = ring_h/len(left)
        for i, room in enumerate(left):
            _draw_room(ax, x0-4.0, y0+i*seg, 4.0, seg, room)

    right = sides["right"]
    if right:
        seg = ring_h/len(right)
        for i, room in enumerate(right):
            _draw_room(ax, x0+ring_w, y0+i*seg, 4.0, seg, room)

    c = candidate["criteria"]
    subtitle = (
        f"Score {candidate['score']:.1f} | Adj {c['Adjacency']:.0f} | "
        f"Privacy {c['Privacy']:.0f} | Zoning {c['Zoning']:.0f} | "
        f"Social {c['Social']:.0f} | Circulation {c['Circulation']:.0f}"
    )
    ax.set_title(title, fontsize=13, pad=12)
    ax.text(0.5, 1.01, subtitle, transform=ax.transAxes, ha="center", va="bottom", fontsize=8.5)
    ax.set_xlim(x0-7, x0+ring_w+7)
    ax.set_ylim(y0-7, y0+ring_h+7)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig

def fig_to_png_bytes(fig):
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=190, bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()
