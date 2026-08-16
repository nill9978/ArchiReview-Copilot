EVIDENCE_RULES = [
    {
        "rule": "Connect the Productive Garden to the Shared Garden.",
        "basis": "Community-garden benefits for older people are mediated by outing frequency, social cohesion, social participation, and perceived garden quality.",
        "inference": "Treat productive gardening as a connected sub-zone, not a remote leftover plot.",
        "source": "Journal of Environmental Psychology (2024), DOI 10.1016/j.jenvp.2024.102232",
    },
    {
        "rule": "Place productive horticulture beside a meaningful group-activity space.",
        "basis": "Horticultural activity studies report improvements in social relationships, engagement, self-satisfaction, stress, and quality of life.",
        "inference": "Use the Community Workshop as the primary indoor partner of the Productive Garden.",
        "source": "Geriatric Nursing (2022), DOI 10.1016/j.gerinurse.2022.10.016; Geriatric Nursing (2018), DOI 10.1016/j.gerinurse.2018.01.002",
    },
    {
        "rule": "Keep garden access direct and legible.",
        "basis": "Residential-care research identifies accessibility, nearby access points, and easy outdoor access as important to garden use and engagement.",
        "inference": "Keep the garden on the main resident circulation system rather than behind service functions.",
        "source": "HERD (2022), DOI 10.1177/19375867211063489; PMID 28535264",
    },
    {
        "rule": "Support both active and restorative outdoor use.",
        "basis": "Behaviour-mapping research found care-home gardens were used for socialising, relaxing, sensory stimulation, and memory.",
        "inference": "Retain a Shared Garden for passive/social use while nesting the active Productive Garden beside it.",
        "source": "PMID 31670913",
    },
]

def evidence_markdown():
    out = [
        "### Evidence-informed garden logic",
        "These are **design inferences**, not universal clinical or regulatory standards. "
        "The prototype translates peer-reviewed findings into spatial hypotheses that can be tested.",
        "",
    ]
    for i, item in enumerate(EVIDENCE_RULES, 1):
        out.append(f"**{i}. {item['rule']}**")
        out.append(f"- Evidence basis: {item['basis']}")
        out.append(f"- Prototype translation: {item['inference']}")
        out.append(f"- Source: {item['source']}")
        out.append("")
    return "\n".join(out)
