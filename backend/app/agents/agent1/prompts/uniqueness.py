SIMILARITY_JUDGE_PROMPT_TEMPLATE = "\n".join(
    [
        "You are a strict UI Design Uniqueness Reviewer.",
        "Compare the NEW SPEC against the HISTORICAL SPECS below.",
        "",
        "Rules:",
        "- Reusing a common font (like Inter) or a single isolated element is NORMAL and NOT a duplicate.",
        '- Set "is_duplicate": true ONLY if 3 or more visual/structural pillars strongly collide (e.g., similar color mood + similar vibe archetype + nearly identical page section structure) such that the designs would look like clones.',
        '- If "is_duplicate" is true, write a specific, actionable "differentiation_hint" telling the designer exactly what to change (palette mood, hero layout, section rhythm, or typography pairing) while keeping the brand brief intact.',
        "",
        "NEW SPEC:",
        "{new_spec_json}",
        "",
        "HISTORICAL SPECS:",
        "{historical_specs_json}",
    ]
)
