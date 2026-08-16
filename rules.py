from __future__ import annotations

def _pair(a: str, b: str):
    return tuple(sorted((str(a), str(b))))

def evaluate_project(project: dict) -> dict:
    rooms = project.get("rooms", []) or []
    room_by_id = {str(r.get("id")): r for r in rooms if r.get("id")}
    adjacency_pairs = {
        _pair(a, b)
        for pair in (project.get("adjacencies", []) or [])
        if isinstance(pair, (list, tuple)) and len(pair) == 2
        for a, b in [pair]
        if str(a) in room_by_id and str(b) in room_by_id
    }

    checks = []

    def add(passed, severity, category, issue, evidence, recommendation, penalty):
        checks.append({
            "passed": bool(passed),
            "severity": severity,
            "category": category,
            "issue": issue,
            "evidence": evidence,
            "recommendation": recommendation,
            "penalty": 0 if passed else float(penalty),
        })

    for room in rooms:
        if not room.get("id"):
            continue
        name = room.get("name", room.get("id"))
        area = float(room.get("area", 0) or 0)
        min_area = float(room.get("min_area", 0) or 0)

        if min_area > 0:
            passed = area >= min_area
            add(
                passed,
                "High" if not passed else "Info",
                "Room area",
                f"{name} {'meets' if passed else 'does not meet'} its minimum area.",
                f"Current area: {area:.1f} m²; minimum: {min_area:.1f} m².",
                "Retain current area." if passed else f"Increase {name} or revise the project requirement.",
                8,
            )

        if bool(room.get("daylight_required")):
            passed = bool(room.get("external_wall"))
            add(
                passed,
                "Medium" if not passed else "Info",
                "Daylight access",
                f"{name} {'has' if passed else 'lacks'} external-wall access.",
                f"Daylight required: yes; external-wall access: {'yes' if passed else 'no'}.",
                "Retain perimeter access." if passed else f"Relocate {name} to the perimeter or document another daylight strategy.",
                6,
            )

    constraints = project.get("constraints", {}) or {}

    for req in constraints.get("required_adjacencies", []) or []:
        pair = req.get("rooms", [])
        if len(pair) != 2:
            continue
        a, b = map(str, pair)
        passed = _pair(a, b) in adjacency_pairs
        an = room_by_id.get(a, {}).get("name", a)
        bn = room_by_id.get(b, {}).get("name", b)
        sev = req.get("severity", "High")
        add(
            passed, sev, "Required adjacency",
            f"{an} and {bn} {'are' if passed else 'are not'} adjacent.",
            f"Requirement: {an} ↔ {bn}.",
            "Maintain this relationship." if passed else f"Create a direct or near-direct relationship between {an} and {bn}.",
            10 if sev == "High" else 6,
        )

    for req in constraints.get("avoid_adjacencies", []) or []:
        pair = req.get("rooms", [])
        if len(pair) != 2:
            continue
        a, b = map(str, pair)
        passed = _pair(a, b) not in adjacency_pairs
        an = room_by_id.get(a, {}).get("name", a)
        bn = room_by_id.get(b, {}).get("name", b)
        sev = req.get("severity", "Medium")
        add(
            passed, sev, "Avoid adjacency",
            f"{an} and {bn} {'are separated' if passed else 'are directly adjacent'}.",
            f"Constraint: avoid direct adjacency between {an} and {bn}.",
            "Maintain separation." if passed else "Introduce a buffer or relocate one of the spaces.",
            9 if sev == "High" else 6,
        )

    total = float(project.get("total_floor_area", 0) or 0)
    circulation = float(project.get("circulation_area", 0) or 0)
    max_ratio = float(constraints.get("max_circulation_ratio", 0.25) or 0.25)
    if total > 0:
        ratio = circulation / total
        passed = ratio <= max_ratio
        add(
            passed,
            "Medium" if not passed else "Info",
            "Circulation efficiency",
            f"Circulation ratio is {ratio:.1%}.",
            f"Target maximum: {max_ratio:.1%}.",
            "Retain current circulation strategy." if passed else "Review corridor lengths, duplicated routes, and dead ends.",
            7,
        )

    score = max(0, round(100 - sum(c["penalty"] for c in checks), 1))
    return {
        "score": score,
        "passed": sum(1 for c in checks if c["passed"]),
        "failed": sum(1 for c in checks if not c["passed"]),
        "checks": checks,
    }

def criterion_scores(result: dict) -> dict:
    groups = {
        "Functional": {"Required adjacency", "Avoid adjacency"},
        "Daylight": {"Daylight access"},
        "Area": {"Room area"},
        "Circulation": {"Circulation efficiency"},
    }
    scores = {}
    for criterion, categories in groups.items():
        penalties = sum(
            float(c.get("penalty", 0) or 0)
            for c in result.get("checks", [])
            if c["category"] in categories
        )
        scores[criterion] = max(0.0, round(100.0 - penalties, 1))
    return scores
