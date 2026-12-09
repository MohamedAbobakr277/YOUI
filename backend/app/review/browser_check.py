"""Run each untrusted render in a fresh Chromium context with a hard deadline."""
import json
import os
import subprocess
import sys
from pathlib import Path

from app.review.assets import DIRECTORY, SCRIPTS
from app.review.spec_check import check_rendered


class BrowserUnavailable(RuntimeError):
    pass


def browser_check(source, css, config, cta, sections):
    if any(not (DIRECTORY / name).is_file() for name in SCRIPTS):
        raise BrowserUnavailable("Install review assets with python -m app.review.assets.")
    request = dict(source=source, css=css, config=config, cta=cta, sections=sections)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.review.browser_check"], input=json.dumps(request),
            capture_output=True, text=True, timeout=120, cwd=Path(__file__).resolve().parents[2],
        )
    except subprocess.TimeoutExpired as exc:
        if b"starting page render" not in (exc.stderr or b""):
            raise BrowserUnavailable("Chromium did not finish initializing the review harness.") from exc
        return [("runtime", "Page exceeded its render deadline.")]
    if result.returncode:
        raise BrowserUnavailable("Chromium or axe initialization failed: " + result.stderr[-1500:])
    return json.loads(result.stdout)


def render(source, css, config, cta, sections):
    from axe_playwright_python.sync_playwright import Axe
    from playwright.sync_api import Error, sync_playwright

    issues = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("YOUI_CHROMIUM_PATH"), chromium_sandbox=True,
            env={k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LANG") if k in os.environ},
        )
        context = browser.new_context(viewport={"width": 375, "height": 812}, offline=True,
                                      service_workers="block", accept_downloads=False)
        context.route("**/*", lambda route: route.abort())
        page = context.new_page()
        page.set_default_timeout(5000)
        page.set_content("""<!doctype html><html lang="en"><head><title>Review</title>
        <meta http-equiv="Content-Security-Policy" content="default-src 'none';
        script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data:;
        form-action 'none'; base-uri 'none'"></head><body><div id="root"></div></body></html>""")
        for name in SCRIPTS:
            page.add_script_tag(path=DIRECTORY / name)
        page.evaluate("config => { tailwind.config = config }", config)
        page.add_style_tag(content=css)
        page.on("pageerror", lambda error: issues.append(("runtime", str(error)[:400])))
        page.on("console", lambda msg: issues.append(("runtime", msg.text[:400])) if msg.type == "error" else None)
        print("starting page render", file=sys.stderr, flush=True)
        try:
            page.evaluate("""source => {
                const code = Babel.transform(source, {presets: ["react"], plugins: ["transform-modules-commonjs"]}).code;
                const exports = {};
                new Function("exports", "require", code)(exports, id => {
                    if (id === "react") return React;
                    throw Error("Unsupported import");
                });
                ReactDOM.flushSync(() => ReactDOM.createRoot(document.querySelector("#root"))
                    .render(React.createElement(exports.default)));
            }""", source)
            page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
            if page.evaluate("document.documentElement.scrollWidth") > 375:
                issues.append(("overflow", "Horizontal overflow at 375px."))
            markers = page.locator("#root [data-section]")
            order = markers.evaluate_all("nodes => nodes.map(n => n.dataset.section)")
            issues.extend(check_rendered(page.locator("#root").inner_text(), order, cta, sections))
            if markers.evaluate_all("ns => ns.some(n => !n.textContent.trim() && !n.querySelector('svg'))"):
                issues.append(("content", "Empty rendered section."))
        except Error as exc:
            issues.append(("runtime", str(exc)[:400]))
        else:
            result = Axe().run(page, options={"runOnly": ["color-contrast"]})
            for violation in result.response["violations"]:
                for node in violation["nodes"]:
                    issues.append(("contrast", f"Insufficient contrast at {node['target']}"))
        finally:
            browser.close()
    return issues


if __name__ == "__main__":
    print(json.dumps(render(**json.load(sys.stdin))))
