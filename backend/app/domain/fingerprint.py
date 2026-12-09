import secrets
import time
from typing import Any


def generate_spec_id() -> str:
    return f"youi_{int(time.time() * 1000)}_{secrets.token_hex(2)}"


def section_label(section: dict[str, Any] | str) -> str:
    if isinstance(section, str):
        return section
    parts = [section["type"], *section["content"].values()]
    return " — ".join(part for part in parts if part)


def build_fingerprint_text(spec: dict[str, Any]) -> str:
    pillars = spec["pillars"]
    pages_summary = "; ".join(
        f"{page['name']} ({', '.join(map(section_label, page.get('sections', [])))})"
        for page in pillars.get("desired_pages", [])
    )

    brand_identity = pillars["brand_identity"]
    target_audience = pillars["target_audience"]
    color_palette = pillars["color_palette"]
    typography = pillars["typography"]
    call_to_action = pillars["call_to_action"]

    return ". ".join(
        [
            f"Industry: {spec['industry']}",
            f"Vibe: {', '.join(brand_identity.get('vibe_keywords', []))}, {brand_identity['visual_archetype']}",
            f"Audience: {target_audience['primary_persona']} ({target_audience['device_priority']})",
            f"Palette: {color_palette['theme_mode']} theme, {color_palette['mood']}",
            f"Typography: {typography['pairing_style']} ({typography['heading_font']} / {typography['body_font']})",
            f"CTA: {call_to_action['cta_style']}, {call_to_action['placement_strategy']}",
            f"Pages: {pages_summary}",
        ]
    )
