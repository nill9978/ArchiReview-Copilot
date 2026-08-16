from __future__ import annotations

def answer_question(question: str, project: dict, result: dict, route_metrics: dict | None = None) -> str:
    q = question.lower()
    if route_metrics and any(k in q for k in ["route", "path", "walk", "distance", "nurse", "resident"]):
        lines = ["Approximate circulation metrics from the generated schematic:"]
        if route_metrics.get("resident_path_m") is not None:
            lines.append(f"- Resident route: **{route_metrics['resident_path_m']:.1f} m**")
        if route_metrics.get("staff_path_m") is not None:
            lines.append(f"- Staff/nurse route: **{route_metrics['staff_path_m']:.1f} m**")
        lines.append("These are schematic centerline distances, not surveyed or BIM-derived travel distances.")
        return "\n".join(lines)

    issues = [c for c in result.get("checks", []) if not c.get("passed")]
    if not issues:
        return (
            "No deterministic rule violations were detected in the current alternative. "
            "The next review should focus on design quality, constructability, and requirements not yet encoded."
        )

    priority = {"High": 0, "Medium": 1, "Low": 2, "Info": 3}
    issues = sorted(issues, key=lambda x: priority.get(x["severity"], 9))[:4]

    lines = ["Based on the current project data, I would review:"]
    for i, item in enumerate(issues, 1):
        lines.append(
            f"{i}. **{item['category']} ({item['severity']})**: "
            f"{item['issue']} Evidence: {item['evidence']} "
            f"Suggested action: {item['recommendation']}"
        )
    return "\n".join(lines)

def compare_alternatives(results: dict, weighted_scores: dict, criteria: dict, route_metrics: dict) -> str:
    labels = list(results.keys())
    best = max(labels, key=lambda x: weighted_scores[x])
    lines = [
        f"With the current designer-defined weights, **Alternative {best}** has the highest weighted score "
        f"({weighted_scores[best]:.1f}/100)."
    ]
    for label in labels:
        rm = route_metrics.get(label, {})
        rp = rm.get("resident_path_m")
        sp = rm.get("staff_path_m")
        route_text = []
        if rp is not None:
            route_text.append(f"resident ≈ {rp:.1f} m")
        if sp is not None:
            route_text.append(f"staff ≈ {sp:.1f} m")
        if route_text:
            lines.append(f"- **Alternative {label} routes:** " + ", ".join(route_text))
    lines.append(
        "\nThe preference result is sensitive to the encoded requirements and designer weights, "
        "so it should be read as decision support rather than an objective optimum."
    )
    return "\n".join(lines)
