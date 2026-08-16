from __future__ import annotations
from io import BytesIO
import math
import textwrap
import heapq
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc, FancyArrowPatch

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
CORRIDOR_COLOR = "#fff4bf"
OUTDOOR_COLOR = "#d9f99d"
WALL = "#111827"
WINDOW = "#2563eb"
RESIDENT_ROUTE = "#0f766e"
STAFF_ROUTE = "#b91c1c"

def _zone(room):
    return str(room.get("zone", "")).lower()

def _is_outdoor(room):
    return str(room.get("type", "")).lower() == "outdoor"

def _room_dims(room, max_ratio=1.8, min_side=2.4):
    area = max(float(room.get("area", 0) or 0), min_side * min_side)
    w = math.sqrt(area * 1.25)
    h = area / w
    ratio = max(w / h, h / w)
    if ratio > max_ratio:
        long_side = math.sqrt(area * max_ratio)
        short_side = area / long_side
        w, h = max(long_side, short_side), min(long_side, short_side)
    if min(w, h) < min_side:
        if w < h:
            w = min_side
            h = area / w
        else:
            h = min_side
            w = area / h
    return float(w), float(h)

def _req_weights(project):
    weights = {}
    for item in project.get("constraints", {}).get("required_adjacencies", []) or []:
        rooms = item.get("rooms", [])
        if len(rooms) != 2:
            continue
        a, b = map(str, rooms)
        sev = str(item.get("severity", "Medium")).lower()
        value = 3 if sev == "high" else 2 if sev == "medium" else 1
        weights[(a, b)] = value
        weights[(b, a)] = value
    return weights

def _greedy_order(project, rooms, preferred_first=None):
    if not rooms:
        return []
    room_ids = {str(r.get("id")): r for r in rooms}
    weights = _req_weights(project)

    if preferred_first and preferred_first in room_ids:
        current = preferred_first
    else:
        current = max(
            room_ids,
            key=lambda rid: sum(weights.get((rid, other), 0) for other in room_ids if other != rid),
        )

    ordered = [room_ids[current]]
    remaining = set(room_ids) - {current}

    while remaining:
        nxt = max(
            remaining,
            key=lambda rid: (
                weights.get((current, rid), 0),
                sum(weights.get((rid, other), 0) for other in remaining if other != rid),
                float(room_ids[rid].get("area", 0) or 0),
            ),
        )
        ordered.append(room_ids[nxt])
        remaining.remove(nxt)
        current = nxt
    return ordered

def _wrapped_label(room, width=16):
    name = str(room.get("name", room.get("id", "")))
    name = "\n".join(textwrap.wrap(name, width=width))
    area = float(room.get("area", 0) or 0)
    return f"{name}\n{area:.0f} m²"

def _draw_window(ax, x, y, w, h, side):
    if side == "top":
        ax.plot([x+w*0.30, x+w*0.70], [y+h, y+h], color=WINDOW, lw=3)
    elif side == "bottom":
        ax.plot([x+w*0.30, x+w*0.70], [y, y], color=WINDOW, lw=3)
    elif side == "left":
        ax.plot([x, x], [y+h*0.30, y+h*0.70], color=WINDOW, lw=3)
    elif side == "right":
        ax.plot([x+w, x+w], [y+h*0.30, y+h*0.70], color=WINDOW, lw=3)

def _draw_room(ax, x, y, w, h, room, door_side, exterior_side=None):
    fill = OUTDOOR_COLOR if _is_outdoor(room) else ZONE_COLORS.get(_zone(room), "#ffffff")
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor="none"))

    if _is_outdoor(room):
        ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor="#4d7c0f", linewidth=1.8, linestyle="--"))
        ax.text(x+w/2, y+h/2, _wrapped_label(room), ha="center", va="center", fontsize=8)
        return None

    door = min(1.0, 0.28 * (w if door_side in ("top","bottom") else h))
    lw = 2.1

    if door_side in ("top","bottom"):
        gy = y+h if door_side == "top" else y
        gx1 = x + (w-door)/2
        gx2 = gx1 + door
        ax.plot([x, gx1], [gy, gy], color=WALL, lw=lw)
        ax.plot([gx2, x+w], [gy, gy], color=WALL, lw=lw)
        oy = y if door_side == "top" else y+h
        ax.plot([x, x+w], [oy, oy], color=WALL, lw=lw)
        ax.plot([x, x], [y, y+h], color=WALL, lw=lw)
        ax.plot([x+w, x+w], [y, y+h], color=WALL, lw=lw)

        hinge = gx1
        if door_side == "bottom":
            ax.plot([hinge, hinge], [gy, gy+door], color=WALL, lw=1)
            ax.add_patch(Arc((hinge, gy), 2*door, 2*door, theta1=0, theta2=90, color=WALL, lw=0.8))
            door_point = (x+w/2, gy)
        else:
            ax.plot([hinge, hinge], [gy, gy-door], color=WALL, lw=1)
            ax.add_patch(Arc((hinge, gy), 2*door, 2*door, theta1=270, theta2=360, color=WALL, lw=0.8))
            door_point = (x+w/2, gy)
    else:
        gx = x if door_side == "left" else x+w
        gy1 = y + (h-door)/2
        gy2 = gy1 + door
        ax.plot([gx, gx], [y, gy1], color=WALL, lw=lw)
        ax.plot([gx, gx], [gy2, y+h], color=WALL, lw=lw)
        ox = x+w if door_side == "left" else x
        ax.plot([ox, ox], [y, y+h], color=WALL, lw=lw)
        ax.plot([x, x+w], [y, y], color=WALL, lw=lw)
        ax.plot([x, x+w], [y+h, y+h], color=WALL, lw=lw)

        hinge = gy1
        if door_side == "left":
            ax.plot([gx, gx+door], [hinge, hinge], color=WALL, lw=1)
            ax.add_patch(Arc((gx, hinge), 2*door, 2*door, theta1=0, theta2=90, color=WALL, lw=0.8))
        else:
            ax.plot([gx, gx-door], [hinge, hinge], color=WALL, lw=1)
            ax.add_patch(Arc((gx, hinge), 2*door, 2*door, theta1=90, theta2=180, color=WALL, lw=0.8))
        door_point = (gx, y+h/2)

    if room.get("daylight_required") and room.get("external_wall") and exterior_side:
        _draw_window(ax, x, y, w, h, exterior_side)

    fontsize = 7 if min(w, h) < 3.1 else 8
    ax.text(x+w/2, y+h/2, _wrapped_label(room), ha="center", va="center", fontsize=fontsize)
    return door_point

class RouteGraph:
    def __init__(self):
        self.adj = {}
        self.coords = {}

    def add_node(self, name, xy):
        self.coords[name] = tuple(map(float, xy))
        self.adj.setdefault(name, [])

    def add_edge(self, a, b):
        xa, ya = self.coords[a]
        xb, yb = self.coords[b]
        d = math.hypot(xa-xb, ya-yb)
        self.adj[a].append((b, d))
        self.adj[b].append((a, d))

    def shortest_path(self, start, end):
        if start not in self.adj or end not in self.adj:
            return None, None
        pq = [(0.0, start, None)]
        dist = {start: 0.0}
        prev = {}
        while pq:
            d, node, parent = heapq.heappop(pq)
            if d != dist[node]:
                continue
            if parent is not None:
                prev[node] = parent
            if node == end:
                break
            for nb, w in self.adj[node]:
                nd = d+w
                if nd < dist.get(nb, float("inf")):
                    dist[nb] = nd
                    heapq.heappush(pq, (nd, nb, node))
        if end not in dist:
            return None, None
        path = [end]
        while path[-1] != start:
            path.append(prev[path[-1]])
        path.reverse()
        return path, dist[end]

def _draw_route(ax, graph, path, color, label):
    if not path or len(path) < 2:
        return
    pts = [graph.coords[n] for n in path]
    for a, b in zip(pts[:-1], pts[1:]):
        ax.add_patch(
            FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=color, linewidth=2.2)
        )
    ax.text(pts[-1][0], pts[-1][1], f"  {label}", color=color, fontsize=8, va="center")

def _build_line_graph(door_points, corridor_y, x_min, x_max):
    graph = RouteGraph()
    xs = [x_min, x_max] + [p[0] for p in door_points.values()]
    xs = sorted(set(round(float(x), 4) for x in xs))
    for i, x in enumerate(xs):
        graph.add_node(f"c{i}", (x, corridor_y))
    for i in range(len(xs)-1):
        graph.add_edge(f"c{i}", f"c{i+1}")

    for rid, (x, y) in door_points.items():
        graph.add_node(rid, (x, y))
        idx = min(range(len(xs)), key=lambda i: abs(xs[i]-x))
        graph.add_edge(rid, f"c{idx}")
    return graph

def _route_metrics_and_draw(ax, graph, room_nodes):
    metrics = {"resident_path_m": None, "staff_path_m": None}

    # resident: entrance -> lounge
    if "ENT" in room_nodes and "LOUNGE" in room_nodes:
        path, d = graph.shortest_path("ENT", "LOUNGE")
        if path:
            metrics["resident_path_m"] = d
            _draw_route(ax, graph, path, RESIDENT_ROUTE, "Resident")

    # staff: nurse -> private
    if "NUR" in room_nodes and "PRIV" in room_nodes:
        path, d = graph.shortest_path("NUR", "PRIV")
        if path:
            metrics["staff_path_m"] = d
            _draw_route(ax, graph, path, STAFF_ROUTE, "Staff")
    return metrics

def _finalize(ax, title, subtitle):
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=14, pad=14)
    ax.text(0.5, 1.01, subtitle, transform=ax.transAxes, ha="center", va="bottom", fontsize=9)

def generate_spine(project):
    indoor = [r for r in project.get("rooms", []) if not _is_outdoor(r)]
    outdoor = [r for r in project.get("rooms", []) if _is_outdoor(r)]

    upper_zones = {"private","semi-private","staff","service","clinical","restricted"}
    upper = [r for r in indoor if _zone(r) in upper_zones]
    lower = [r for r in indoor if r not in upper]

    upper = _greedy_order(project, upper, preferred_first="PRIV")
    lower = _greedy_order(project, lower, preferred_first="ENT")

    upper_dims = [_room_dims(r) for r in upper]
    lower_dims = [_room_dims(r) for r in lower]
    corridor_w = 2.0
    margin = 1.0
    upper_len = sum(w for w, h in upper_dims)
    lower_len = sum(w for w, h in lower_dims)
    corridor_len = max(upper_len, lower_len) + 2*margin
    corridor_y = 8.0

    fig, ax = plt.subplots(figsize=(14, 8))
    ax.add_patch(Rectangle((0, corridor_y), corridor_len, corridor_w,
                           facecolor=CORRIDOR_COLOR, edgecolor=WALL, linewidth=1.4))
    ax.text(corridor_len/2, corridor_y+corridor_w/2, "MAIN CORRIDOR  ≈ 2.0 m",
            ha="center", va="center", fontsize=9, fontweight="bold")

    door_points = {}
    room_boxes = {}

    x = margin
    max_lower_h = 0
    for room, (w, h) in zip(lower, lower_dims):
        y = corridor_y - h
        door_points[str(room["id"])] = _draw_room(ax, x, y, w, h, room, "top", "bottom")
        room_boxes[str(room["id"])] = (x, y, w, h)
        x += w
        max_lower_h = max(max_lower_h, h)

    x = margin
    max_upper_h = 0
    for room, (w, h) in zip(upper, upper_dims):
        y = corridor_y + corridor_w
        door_points[str(room["id"])] = _draw_room(ax, x, y, w, h, room, "bottom", "top")
        room_boxes[str(room["id"])] = (x, y, w, h)
        x += w
        max_upper_h = max(max_upper_h, h)

    # Evidence-informed horticultural zone:
    # Productive Garden is integrated with Shared Garden and anchored to Workshop.
    garden = next((r for r in outdoor if str(r.get("id")) == "GARD"), None)
    prod = next((r for r in outdoor if str(r.get("id")) == "PROD"), None)
    others = [r for r in outdoor if r not in (garden, prod)]

    work_box = room_boxes.get("WORK")
    anchor_x = work_box[0] if work_box else margin

    # size gardens before setting vertical position
    gd = _room_dims(garden, max_ratio=1.6, min_side=4.0) if garden else (0.0, 0.0)
    pd = _room_dims(prod, max_ratio=1.6, min_side=4.0) if prod else (0.0, 0.0)
    max_gh = max(gd[1], pd[1], 0.0)
    outdoor_y = corridor_y - max_lower_h - max_gh - 2.5
    ox = max(margin, anchor_x - max(gd[0], 6.0) * 0.35)

    if garden:
        gw, gh = gd
        _draw_room(ax, ox, outdoor_y, gw, gh, garden, "top")
        if prod:
            pw, ph = pd
            px = ox + gw
            py = outdoor_y
            _draw_room(ax, px, py, pw, ph, prod, "top")
            # activity connection to workshop
            if work_box:
                wx, wy, ww, wh = work_box
                ax.plot([wx + ww/2, px + pw/2], [wy, py + ph],
                        linestyle=":", color="#4d7c0f", lw=1.4)
            ox = px + pw + 1.5
        else:
            ox = ox + gw + 1.5
    elif prod:
        pw, ph = pd
        _draw_room(ax, ox, outdoor_y, pw, ph, prod, "top")
        ox += pw + 1.5

    for room in others:
        w, h = _room_dims(room, max_ratio=1.6, min_side=4.0)
        _draw_room(ax, ox, outdoor_y, w, h, room, "top")
        ox += w + 1.5

    graph = _build_line_graph(door_points, corridor_y+corridor_w/2, 0, corridor_len)
    metrics = _route_metrics_and_draw(ax, graph, set(door_points))

    ax.set_xlim(-2, max(corridor_len+2, ox+1))
    ax.set_ylim(outdoor_y-2, corridor_y+corridor_w+max_upper_h+3)
    _finalize(
        ax,
        project.get("project_name", "Spine"),
        "Adjacency-weighted ordering, bounded room proportions, direct corridor access, and schematic travel paths."
    )
    return fig, metrics

def _assign_courtyard_sides(project, indoor):
    top = [r for r in indoor if _zone(r) in {"semi-public","community"}]
    bottom = [r for r in indoor if _zone(r) in {"private","semi-private","clinical"}]
    left = [r for r in indoor if _zone(r) in {"public","staff"}]
    right = [r for r in indoor if _zone(r) in {"service","restricted"}]

    assigned = set(id(r) for g in [top,bottom,left,right] for r in g)
    for r in indoor:
        if id(r) not in assigned:
            target = min([top,bottom,left,right], key=len)
            target.append(r)

    return (
        _greedy_order(project, top),
        _greedy_order(project, bottom),
        _greedy_order(project, left, preferred_first="ENT"),
        _greedy_order(project, right),
    )

def generate_courtyard(project):
    indoor = [r for r in project.get("rooms", []) if not _is_outdoor(r)]
    outdoor = [r for r in project.get("rooms", []) if _is_outdoor(r)]
    top, bottom, left, right = _assign_courtyard_sides(project, indoor)

    # dimensions, rotate side rooms so the shorter dimension is outward where possible
    td = [_room_dims(r) for r in top]
    bd = [_room_dims(r) for r in bottom]
    ld = [_room_dims(r) for r in left]
    rd = [_room_dims(r) for r in right]

    top_len = sum(w for w,h in td)
    bottom_len = sum(w for w,h in bd)
    left_len = sum(w for w,h in ld)
    right_len = sum(w for w,h in rd)

    corr = 2.0
    ring_w = max(18.0, top_len, bottom_len)
    ring_h = max(14.0, left_len, right_len)
    x0, y0 = 8.0, 8.0

    fig, ax = plt.subplots(figsize=(14, 10))

    # corridor ring
    ax.add_patch(Rectangle((x0, y0), ring_w, corr, facecolor=CORRIDOR_COLOR, edgecolor=WALL, linewidth=1.2))
    ax.add_patch(Rectangle((x0, y0+ring_h-corr), ring_w, corr, facecolor=CORRIDOR_COLOR, edgecolor=WALL, linewidth=1.2))
    ax.add_patch(Rectangle((x0, y0+corr), corr, ring_h-2*corr, facecolor=CORRIDOR_COLOR, edgecolor=WALL, linewidth=1.2))
    ax.add_patch(Rectangle((x0+ring_w-corr, y0+corr), corr, ring_h-2*corr, facecolor=CORRIDOR_COLOR, edgecolor=WALL, linewidth=1.2))

    garden = next((r for r in outdoor if str(r.get("id"))=="GARD"), None)
    prod = next((r for r in outdoor if str(r.get("id"))=="PROD"), None)

    inner_x = x0 + corr
    inner_y = y0 + corr
    inner_w = ring_w - 2*corr
    inner_h = ring_h - 2*corr

    # Main shared garden + contiguous productive sub-zone.
    prod_fraction = 0.30 if prod else 0.0
    prod_w = inner_w * prod_fraction
    shared_w = inner_w - prod_w

    ax.add_patch(Rectangle((inner_x, inner_y), shared_w, inner_h,
                           facecolor=OUTDOOR_COLOR, edgecolor="#4d7c0f", linewidth=2))
    ax.text(inner_x + shared_w/2, inner_y + inner_h/2,
            _wrapped_label(garden, 20) if garden else "SHARED GARDEN",
            ha="center", va="center", fontsize=10, fontweight="bold")

    if prod:
        ax.add_patch(Rectangle((inner_x + shared_w, inner_y), prod_w, inner_h,
                               facecolor="#bef264", edgecolor="#4d7c0f",
                               linewidth=2, linestyle="--"))
        ax.text(inner_x + shared_w + prod_w/2, inner_y + inner_h/2,
                _wrapped_label(prod, 16),
                ha="center", va="center", fontsize=9, fontweight="bold")

    door_points = {}

    # top
    x = x0 + (ring_w-top_len)/2
    for room,(w,h) in zip(top,td):
        y = y0+ring_h
        door_points[str(room["id"])] = _draw_room(ax, x,y,w,h,room,"bottom","top")
        x += w

    # bottom
    x = x0 + (ring_w-bottom_len)/2
    for room,(w,h) in zip(bottom,bd):
        y = y0-h
        door_points[str(room["id"])] = _draw_room(ax, x,y,w,h,room,"top","bottom")
        x += w

    # left, rotate dims so segment length uses larger dimension
    y = y0 + (ring_h-left_len)/2
    for room,(w,h) in zip(left,ld):
        seg = w
        depth = h
        door_points[str(room["id"])] = _draw_room(ax, x0-depth,y,depth,seg,room,"right","left")
        y += seg

    # right
    y = y0 + (ring_h-right_len)/2
    for room,(w,h) in zip(right,rd):
        seg = w
        depth = h
        door_points[str(room["id"])] = _draw_room(ax, x0+ring_w,y,depth,seg,room,"left","right")
        y += seg

    # Build corridor graph with door projections and corners
    graph = RouteGraph()
    corners = {
        "bl": (x0+corr/2, y0+corr/2),
        "br": (x0+ring_w-corr/2, y0+corr/2),
        "tr": (x0+ring_w-corr/2, y0+ring_h-corr/2),
        "tl": (x0+corr/2, y0+ring_h-corr/2),
    }
    for n,p in corners.items():
        graph.add_node(n,p)

    # edge helper
    edge_nodes = {"bottom":[("bl",corners["bl"]),("br",corners["br"])],
                  "right":[("br",corners["br"]),("tr",corners["tr"])],
                  "top":[("tl",corners["tl"]),("tr",corners["tr"])],
                  "left":[("bl",corners["bl"]),("tl",corners["tl"])]}

    for rid,(x,y) in door_points.items():
        # choose nearest ring edge centerline
        candidates = {
            "bottom": abs(y-(y0+corr/2)),
            "top": abs(y-(y0+ring_h-corr/2)),
            "left": abs(x-(x0+corr/2)),
            "right": abs(x-(x0+ring_w-corr/2)),
        }
        edge = min(candidates, key=candidates.get)
        if edge in ("bottom","top"):
            proj = (x, y0+corr/2 if edge=="bottom" else y0+ring_h-corr/2)
        else:
            proj = (x0+corr/2 if edge=="left" else x0+ring_w-corr/2, y)
        pname = f"p_{rid}"
        graph.add_node(pname, proj)
        graph.add_node(rid,(x,y))
        graph.add_edge(rid,pname)
        edge_nodes[edge].append((pname,proj))

    for edge,nodes in edge_nodes.items():
        if edge in ("bottom","top"):
            nodes = sorted(nodes,key=lambda item:item[1][0])
        else:
            nodes = sorted(nodes,key=lambda item:item[1][1])
        for (a,_),(b,_) in zip(nodes[:-1],nodes[1:]):
            graph.add_edge(a,b)

    metrics = _route_metrics_and_draw(ax, graph, set(door_points))

    # Productive Garden is integrated inside the courtyard garden zone.

    max_side_depth = max([h for w,h in ld+rd], default=4)
    max_top_h = max([h for w,h in td], default=4)
    max_bottom_h = max([h for w,h in bd], default=4)

    ax.set_xlim(x0-max_side_depth-4, x0+ring_w+max_side_depth+5)
    ax.set_ylim(y0-max_bottom_h-4, y0+ring_h+max_top_h+4)
    _finalize(
        ax,
        project.get("project_name","Courtyard"),
        "Continuous ring corridor, bounded room proportions, adjacency-weighted ordering, and shortest schematic routes."
    )
    return fig, metrics

def _assign_cluster(project, indoor, hub):
    remaining = [r for r in indoor if r is not hub]
    north = [r for r in remaining if _zone(r) in {"private","semi-private","clinical"}]
    west = [r for r in remaining if _zone(r) in {"staff","service","restricted"}]
    east = [r for r in remaining if _zone(r) in {"public","semi-public"}]
    south = [r for r in remaining if _zone(r) in {"community"}]
    assigned = set(id(r) for g in [north,west,east,south] for r in g)
    for r in remaining:
        if id(r) not in assigned:
            min([north,west,east,south], key=len).append(r)
    return (
        _greedy_order(project,north),
        _greedy_order(project,west),
        _greedy_order(project,east,preferred_first="ENT"),
        _greedy_order(project,south),
    )

def generate_cluster(project):
    indoor = [r for r in project.get("rooms", []) if not _is_outdoor(r)]
    outdoor = [r for r in project.get("rooms", []) if _is_outdoor(r)]
    hub = next((r for r in indoor if str(r.get("id"))=="LOUNGE"), indoor[0] if indoor else None)
    north,west,east,south = _assign_cluster(project, indoor, hub)

    hub_w, hub_h = _room_dims(hub, max_ratio=1.5) if hub else (8,6)
    hx, hy = 20.0, 20.0
    branch = 5.0
    corr = 2.0

    fig, ax = plt.subplots(figsize=(14, 10))
    hub_door = _draw_room(ax,hx,hy,hub_w,hub_h,hub,"right",None) if hub else None
    ax.text(hx+hub_w/2,hy+hub_h/2-0.8,"SOCIAL HUB",ha="center",va="center",fontsize=8,fontweight="bold")

    # main cross corridors
    ax.add_patch(Rectangle((hx+hub_w/2-corr/2,hy+hub_h),corr,branch,facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.2))
    ax.add_patch(Rectangle((hx+hub_w/2-corr/2,hy-branch),corr,branch,facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.2))
    ax.add_patch(Rectangle((hx-branch,hy+hub_h/2-corr/2),branch,corr,facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.2))
    ax.add_patch(Rectangle((hx+hub_w,hy+hub_h/2-corr/2),branch,corr,facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.2))

    door_points = {}
    if hub:
        door_points[str(hub["id"])] = hub_door

    # north band with mini-corridor
    nd = [_room_dims(r) for r in north]
    nlen = sum(w for w,h in nd)
    nx = hx+hub_w/2-nlen/2
    ny_corr = hy+hub_h+branch
    ax.add_patch(Rectangle((nx,ny_corr),max(nlen,2),corr,facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.1))
    x = nx
    for room,(w,h) in zip(north,nd):
        door_points[str(room["id"])] = _draw_room(ax,x,ny_corr+corr,w,h,room,"bottom","top")
        x += w

    # south
    sd = [_room_dims(r) for r in south]
    slen = sum(w for w,h in sd)
    sx = hx+hub_w/2-slen/2
    sy_corr = hy-branch-corr
    ax.add_patch(Rectangle((sx,sy_corr),max(slen,2),corr,facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.1))
    x = sx
    for room,(w,h) in zip(south,sd):
        door_points[str(room["id"])] = _draw_room(ax,x,sy_corr-h,w,h,room,"top","bottom")
        x += w

    # west vertical mini corridor
    wd = [_room_dims(r) for r in west]
    wlen = sum(w for w,h in wd)
    wy = hy+hub_h/2-wlen/2
    wx_corr = hx-branch-corr
    ax.add_patch(Rectangle((wx_corr,wy),corr,max(wlen,2),facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.1))
    y = wy
    for room,(w,h) in zip(west,wd):
        seg = w
        depth = h
        door_points[str(room["id"])] = _draw_room(ax,wx_corr-depth,y,depth,seg,room,"right","left")
        y += seg

    # east
    ed = [_room_dims(r) for r in east]
    elen = sum(w for w,h in ed)
    ey = hy+hub_h/2-elen/2
    ex_corr = hx+hub_w+branch
    ax.add_patch(Rectangle((ex_corr,ey),corr,max(elen,2),facecolor=CORRIDOR_COLOR,edgecolor=WALL,lw=1.1))
    y = ey
    for room,(w,h) in zip(east,ed):
        seg = w
        depth = h
        door_points[str(room["id"])] = _draw_room(ax,ex_corr+corr,y,depth,seg,room,"left","right")
        y += seg

    # graph
    graph = RouteGraph()
    hub_center = (hx+hub_w/2,hy+hub_h/2)
    graph.add_node("hub_center",hub_center)

    # central corridor junctions
    junctions = {
        "n0": (hx+hub_w/2,hy+hub_h/2),
        "n1": (hx+hub_w/2,ny_corr+corr/2),
        "s0": (hx+hub_w/2,hy+hub_h/2),
        "s1": (hx+hub_w/2,sy_corr+corr/2),
        "w0": (hx+hub_w/2,hy+hub_h/2),
        "w1": (wx_corr+corr/2,hy+hub_h/2),
        "e0": (hx+hub_w/2,hy+hub_h/2),
        "e1": (ex_corr+corr/2,hy+hub_h/2),
    }
    # unique nodes with center
    for name,xy in junctions.items():
        if name.endswith("0"):
            continue
        graph.add_node(name,xy)
        graph.add_edge("hub_center",name)

    # attach room doors to appropriate mini corridor centerline
    for rid,(x,y) in door_points.items():
        if rid == str(hub.get("id")):
            graph.add_node(rid,(x,y))
            graph.add_edge(rid,"hub_center")
            continue
        graph.add_node(rid,(x,y))
        if y > hy+hub_h+branch:
            proj=(x,ny_corr+corr/2); base="n1"
        elif y < hy-branch:
            proj=(x,sy_corr+corr/2); base="s1"
        elif x < hx-branch:
            proj=(wx_corr+corr/2,y); base="w1"
        else:
            proj=(ex_corr+corr/2,y); base="e1"
        pname=f"p_{rid}"
        graph.add_node(pname,proj)
        graph.add_edge(rid,pname)
        graph.add_edge(pname,base)

    metrics = _route_metrics_and_draw(ax,graph,set(door_points))

    # Evidence-informed active garden cluster:
    # Productive Garden is placed directly below Workshop and touches Shared Garden.
    garden = next((r for r in outdoor if str(r.get("id")) == "GARD"), None)
    prod = next((r for r in outdoor if str(r.get("id")) == "PROD"), None)
    others = [r for r in outdoor if r not in (garden, prod)]

    max_south_h = max([h for w, h in sd], default=0.0)
    south_room_bottom = sy_corr - max_south_h

    workshop = next((r for r in south if str(r.get("id")) == "WORK"), None)
    workshop_idx = south.index(workshop) if workshop in south else None
    if workshop_idx is not None:
        wx = sx + sum(sd[i][0] for i in range(workshop_idx))
        ww, wh = sd[workshop_idx]
        workshop_cx = wx + ww/2
    else:
        workshop_cx = hx + hub_w/2

    pw, ph = _room_dims(prod, max_ratio=1.6, min_side=4) if prod else (0.0, 0.0)
    gw, gh = _room_dims(garden, max_ratio=1.6, min_side=4) if garden else (0.0, 0.0)
    max_gh = max(ph, gh, 0.0)
    zone_top = south_room_bottom - 2.0
    oy = zone_top - max_gh

    if prod:
        px = workshop_cx - pw/2
        py = oy
        _draw_room(ax, px, py, pw, ph, prod, "top")
        ax.plot([workshop_cx, workshop_cx], [south_room_bottom, py+ph],
                linestyle=":", color="#4d7c0f", lw=1.4)
    else:
        px, py = workshop_cx, oy

    if garden:
        gx = px - gw if prod else workshop_cx - gw/2
        gy = oy
        _draw_room(ax, gx, gy, gw, gh, garden, "top")

    ox = (px + pw + 1.5) if prod else (workshop_cx + 1.5)
    for room in others:
        w, h = _room_dims(room, max_ratio=1.6, min_side=4)
        _draw_room(ax, ox, oy, w, h, room, "top")
        ox += w + 1.5

    ax.set_xlim(hx-branch-15,hx+hub_w+branch+20)
    ax.set_ylim(oy-2,ny_corr+corr+max([h for w,h in nd],default=4)+4)
    _finalize(
        ax,
        project.get("project_name","Cluster"),
        "Central social hub with four mini-corridor clusters, bounded room proportions, and route overlays."
    )
    return fig, metrics

def generate_plan(project):
    layout = str(project.get("layout_type","spine")).lower()
    if layout == "courtyard":
        return generate_courtyard(project)
    if layout == "cluster":
        return generate_cluster(project)
    return generate_spine(project)

def fig_to_png_bytes(fig):
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=200, bbox_inches="tight")
    buffer.seek(0)
    return buffer.getvalue()
