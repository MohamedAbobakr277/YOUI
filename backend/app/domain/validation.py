import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any
from pydantic import ValidationError
from app.schemas.spec import DesignSpec

ALLOWED_WEB_FONTS = (
    "Arial", "Georgia", "Helvetica", "Verdana", "Times New Roman", "Inter", "Roboto",
    "Open Sans", "Lato", "Montserrat", "Poppins", "Playfair Display", "DM Sans",
    "DM Serif Display", "Merriweather", "Raleway", "Nunito", "Source Sans 3",
    "Space Grotesk", "IBM Plex Mono", "Work Sans", "Lora", "PT Serif", "Manrope",
    "Outfit", "Cairo", "Tajawal", "Noto Sans Arabic",
)

BLOCKLIST_PATH = Path(__file__).resolve().parents[1] / "config" / "blocklist" / "default_blocklist.json"


@dataclass(frozen=True)
class ValidationResult:
    approved: bool
    reasons: list[str]


@lru_cache(maxsize=1)
def load_blocklist() -> dict[str, Any]:
    if not BLOCKLIST_PATH.exists():
        raise FileNotFoundError(f"Blocklist file missing: {BLOCKLIST_PATH}")
    data = json.loads(BLOCKLIST_PATH.read_text(encoding="utf-8"))
    for key in ("blocked_phrases", "blocked_colors", "blocked_industries"):
        if key not in data or not isinstance(data[key], list):
            raise ValueError(f"Invalid blocklist format: missing list '{key}'")
    return data


def check_schema(spec: dict[str, Any]) -> list[str]:
    try:
        parsed = DesignSpec.model_validate(spec)
    except ValidationError as exc:
        return [f"{'.'.join(map(str, error['loc']))}: {error['msg']}" for error in exc.errors()]

    reasons = []
    for key, value in parsed.pillars.color_palette.tokens.model_dump().items():
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            reasons.append(f"{key} must be a six-digit hex color.")
    for font in (parsed.pillars.typography.heading_font, parsed.pillars.typography.body_font):
        if font not in ALLOWED_WEB_FONTS:
            reasons.append(f"Unsupported web font: {font}")
    return reasons


def check_blocklist(spec: dict[str, Any], user_override: bool = False) -> list[str]:
    if user_override:
        return []

    blocklist = load_blocklist()
    reasons: list[str] = []
    serialized = json.dumps(spec, default=str).lower()

    for phrase in blocklist["blocked_phrases"]:
        if phrase.lower() in serialized:
            reasons.append(f"Blocked phrase detected: '{phrase}'")

    for industry in blocklist["blocked_industries"]:
        if industry.lower() in str(spec.get("industry", "")).lower():
            reasons.append(f"Blocked industry/content detected: '{industry}'")

    tokens = spec.get("pillars", {}).get("color_palette", {}).get("tokens", {})
    for token_name, hex_val in tokens.items():
        if str(hex_val).lower() in {c.lower() for c in blocklist["blocked_colors"]}:
            reasons.append(f"Blocked color '{hex_val}' used in '{token_name}'")

    return reasons


def validate_spec(spec: dict[str, Any], user_override: bool = False) -> ValidationResult:
    reasons = check_schema(spec)
    if not reasons:
        reasons = check_blocklist(spec, user_override=user_override)
    return ValidationResult(approved=not reasons, reasons=reasons)
