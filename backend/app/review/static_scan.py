import re

BLOCKED = {
    "script or embedded document": r"<\s*(?:script|iframe|object|embed|base|img|foreignObject)\b",
    "dynamic code": r"\beval\s*\(|\bnew\s+Function\b|\bimport\s*\(|\brequire\s*\(",
    "unsafe HTML": r"dangerouslySetInnerHTML|\.innerHTML\b|javascript\s*:",
    "browser credentials or parent access": r"\bdocument\s*\.\s*cookie|\bwindow\s*\.\s*(?:parent|top)|\b(?:localStorage|sessionStorage)\b",
    "external request": r"\b(?:fetch|WebSocket|XMLHttpRequest|sendBeacon)\s*\(|(?:https?:)?//[a-z0-9]",
}
IDENTIFIER = r"[A-Za-z_$][\w$]*"
NAMED_BINDING = rf"{IDENTIFIER}(?:\s+as\s+{IDENTIFIER})?"
NAMED_IMPORTS = rf"\{{\s*(?:{NAMED_BINDING}(?:\s*,\s*{NAMED_BINDING})*\s*,?)?\s*\}}"
REACT_IMPORT = re.compile(
    rf"""\bimport\b\s*(?P<binding>{IDENTIFIER}(?:\s*,\s*{NAMED_IMPORTS})?|{NAMED_IMPORTS}|\*\s+as\s+{IDENTIFIER})"""
    r"""\s*\bfrom\s*(['"])react\2(?=[ \t]*(?:;|\r?\n|//|/\*|$))"""
)
MODULE_SYNTAX = re.compile(rf"\bimport\b|\bexport\s*(?:\*(?:\s+as\s+{IDENTIFIER})?|\{{[^}}]*\}})\s*from\b")
REACT_BINDING = re.compile(r"^React\b|^\*\s+as\s+React\b|[{,]\s*(?:default\s+as\s+)?React\s*[,}]")
CODE_FENCE = re.compile(r"\A(\x60{3}|~{3})[^\r\n]*\r?\n(.*?)\r?\n\1\Z", re.DOTALL)
SVG_NAMESPACE = re.compile(r"""xmlns\s*=\s*(["'])http://www\.w3\.org/2000/svg\1""")
GOOGLE_FONT_CSS = re.compile(r"""@import\s+(?:url\()?["']https://fonts\.googleapis\.com/css2?\?[^"'\s]+["']\)?""")


def normalize_jsx(source: str) -> str:
    source = source.strip()
    fence = CODE_FENCE.fullmatch(source)
    if fence:
        source = fence[2].strip()
    if not any(REACT_BINDING.search(match["binding"]) for match in REACT_IMPORT.finditer(source)):
        source = 'import React from "react";\n' + source
    return source


def scan(source: str) -> list[tuple[str, str]]:
    issues = []
    stripped = GOOGLE_FONT_CSS.sub("", SVG_NAMESPACE.sub("", source))
    for reason, pattern in BLOCKED.items():
        if re.search(pattern, stripped, re.I):
            issues.append(("security", reason))
    if MODULE_SYNTAX.search(REACT_IMPORT.sub("", stripped)):
        issues.append(("security", "Only imports from the react module are allowed."))
    if re.search(r"\blorem\s+ipsum\b", source, re.I):
        issues.append(("content", "Placeholder copy detected."))
    if re.search(r"""<([\w.-]+)\b[^<>]*\bdata-section\s*=[^<>]*(?:/>|>\s*</\1\s*>)""", source):
        issues.append(("content", "Empty section."))
    return issues
