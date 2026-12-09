import re

from app.agents.agent2.tokens import generate_tokens
from app.schemas.spec import DesignSpec, DesiredPage


def check_tokens(spec: DesignSpec, files: dict[str, str]) -> list[tuple[str, str]]:
    return [("tokens", f"{path} differs from the approved palette or typography.")
            for path, expected in generate_tokens(spec).items() if files.get(path) != expected]


def check_page(source: str, page: DesiredPage, spec: DesignSpec) -> list[tuple[str, str]]:
    issues = []
    order = [value for _, value in re.findall(r"""\bdata-section\s*=\s*(["'])(.*?)\1""", source)]
    if order != [section.type for section in page.sections]:
        issues.append(("sections", "Section markers must match the specified order."))
    colors = {value.lower() for value in spec.pillars.color_palette.tokens.model_dump().values()}
    for color in re.findall(r"(?<![\w-])#[0-9a-fA-F]{3,8}\b", source):
        if color.lower() not in colors:
            issues.append(("tokens", f"Color {color} is outside the palette."))
    return issues


def check_rendered(text: str, order: list[str], cta: str, sections: list[str]) -> list[tuple[str, str]]:
    issues = []
    if cta not in text:
        issues.append(("cta", "The primary CTA text is missing from the rendered page."))
    if order != sections:
        issues.append(("sections", "Rendered section order differs from the spec."))
    return issues
