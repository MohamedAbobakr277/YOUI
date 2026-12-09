import json
import re
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from app.agents.agent2.tokens import CONFIG, CSS
from app.schemas.spec import DesignSpec, DesiredPage

STARTER = Path(__file__).with_name("starter")


def page_paths(spec: DesignSpec, files: dict[str, str] | None = None) -> dict[str, DesiredPage]:
    pages = _page_paths(spec)
    if files is not None and not pages.keys() <= files.keys():
        legacy_pages = _page_paths(spec, legacy_suffix=True)
        if legacy_pages.keys() <= files.keys():
            return legacy_pages
    return pages


def _page_paths(spec: DesignSpec, *, legacy_suffix: bool = False) -> dict[str, DesiredPage]:
    pages = {}
    for i, page in enumerate(spec.pillars.desired_pages, 1):
        stem = "".join(word[:1].upper() + word[1:] for word in re.findall(r"[A-Za-z0-9]+", page.name))
        if legacy_suffix or not stem.lower().endswith("page"):
            stem = f"{stem or i}Page"
        path = f"src/pages/{stem}.jsx"
        while path in pages:
            path = path.replace(".jsx", f"_{i}.jsx")
        pages[path] = page
    return pages


def build_archive(spec: DesignSpec, files: dict[str, str]) -> bytes:
    pages = page_paths(spec, files)
    if set(files) != {CONFIG, CSS, *pages}:
        raise ValueError("Incomplete or unexpected project files.")
    imports = [f'import Page{i} from "./{path.removeprefix("src/")}";' for i, path in enumerate(pages)]
    labels = json.dumps([page.name for page in pages.values()])
    components = ", ".join(f"Page{i}" for i in range(len(pages)))
    switcher = "\n".join(['import React from "react";', *imports,
        f"const names = {labels};", f"const pages = [{components}];", """
export default function App() {
  const [index, select] = React.useState(0);
  const Page = pages[index];
  return <>
    {pages.length > 1 && <nav aria-label="Pages" className="flex flex-wrap gap-4 p-4">
      {names.map((name, i) => <button key={i} aria-current={index === i ? "page" : undefined}
        onClick={() => select(i)}>{name}</button>)}
    </nav>}
    <Page />
  </>;
}
"""])
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name in ("package.json", "vite.config.js", "postcss.config.js", "index.html", "src/main.jsx", "README.md"):
            archive.write(STARTER / name, name)
        for path, source in {**files, "src/App.jsx": switcher}.items():
            archive.writestr(path, source)
    return buffer.getvalue()
