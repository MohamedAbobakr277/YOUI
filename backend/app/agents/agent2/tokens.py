import json

from app.schemas.spec import DesignSpec

CONFIG = "tailwind.config.js"
CSS = "src/index.css"


def tailwind_config(spec: DesignSpec) -> dict:
    tokens = spec.pillars.color_palette.tokens.model_dump()
    colors = {name.replace("_", "-"): f"var(--{name.replace('_', '-')})" for name in tokens}
    fonts = {role: [f"var(--font-{role})"] for role in ("heading", "body")}
    return {
        "content": ["./index.html", "./src/**/*.{js,jsx}"],
        "theme": {"extend": {"colors": colors, "fontFamily": fonts}},
    }


def generate_tokens(spec: DesignSpec) -> dict[str, str]:
    tokens = spec.pillars.color_palette.tokens.model_dump()
    typography = spec.pillars.typography
    declarations = [f"  --{name.replace('_', '-')}: {value};" for name, value in tokens.items()]
    for role in ("heading", "body"):
        font = getattr(typography, f"{role}_font")
        declarations.append(f'  --font-{role}: "{font}", sans-serif;')
    css = "\n".join([
        "@tailwind base;", "@tailwind components;", "@tailwind utilities;", "",
        ":root {", *declarations, "}", "",
        "body { background: var(--background); color: var(--text-primary); font-family: var(--font-body); }",
        "h1, h2, h3, h4, h5, h6 { font-family: var(--font-heading); }", "",
    ])
    return {CONFIG: "export default " + json.dumps(tailwind_config(spec), indent=2) + ";\n", CSS: css}
