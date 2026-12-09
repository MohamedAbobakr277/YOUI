from typing import Any

from app.domain.fingerprint import section_label


def _build_pages_markdown(pillars: dict[str, Any]) -> str:
    return "\n\n".join(
        "### {name}\n- {sections}".format(
            name=page.get("name", "Page"),
            sections="\n- ".join(map(section_label, page.get("sections", []))),
        )
        for page in pillars.get("desired_pages", [])
    )


def format_spec_markdown(
    spec: dict[str, Any],
    spec_id: str,
    status: str,
    attempt: int,
) -> tuple[str, str]:
    pillars = spec.get("pillars", {})
    project_name = spec.get("project_name", "Untitled")
    doc_title = f"{project_name} UI Design Specification"

    brand = pillars.get("brand_identity", {})
    audience = pillars.get("target_audience", {})
    palette = pillars.get("color_palette", {})
    tokens = palette.get("tokens", {})
    typography = pillars.get("typography", {})
    cta = pillars.get("call_to_action", {})
    components = spec.get("components_and_microinteractions", [])

    pages_markdown = _build_pages_markdown(pillars)

    formatted_doc_text = (
        f"{doc_title}\n"
        "YouI Complete Design Specification\n\n"
        "## Brand & Visual Direction\n"
        f"- Industry: {spec.get('industry', '')}\n"
        f"- Vibe: {', '.join(brand.get('vibe_keywords', []))} ({brand.get('visual_archetype', '')})\n"
        f"- Target Audience: {audience.get('primary_persona', '')} ({audience.get('device_priority', '')})\n"
        f"- Theme & Palette Mood: {palette.get('theme_mode', '')} \u2014 {palette.get('mood', '')}\n"
        f"- Colors: BG {tokens.get('background', '')} | Surface {tokens.get('surface', '')} "
        f"| Primary {tokens.get('primary', '')} | Accent {tokens.get('accent', '')} "
        f"| Text {tokens.get('text_primary', '')}\n"
        f"- Typography: {typography.get('heading_font', '')} (Headings) + "
        f"{typography.get('body_font', '')} (Body) \u2014 {typography.get('pairing_style', '')}\n\n"
        "## Global Layout & CTA Strategy\n"
        f"- Primary CTA: \"{cta.get('primary_cta_text', '')}\" ({cta.get('cta_style', '')})\n"
        f"- Placement: {cta.get('placement_strategy', '')}\n\n"
        f"## Screen-by-Screen Wireframe Breakdown\n{pages_markdown}\n\n"
        "## Component & Micro-interaction Checklist\n"
        "- " + "\n- ".join(components) + "\n\n"
        "---\n"
        f"Spec ID: {spec_id} | "
        f"Uniqueness Status: {status} | "
        f"Regeneration Attempts: {attempt}"
    )

    return doc_title, formatted_doc_text
