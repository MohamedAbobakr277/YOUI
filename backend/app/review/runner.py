from pydantic import BaseModel

from app.agents.agent2.project import page_paths
from app.agents.agent2.tokens import CSS, tailwind_config
from app.review.browser_check import browser_check
from app.review.spec_check import check_page, check_tokens
from app.review.static_scan import scan
from app.schemas.spec import DesignSpec


class Issue(BaseModel):
    check: str
    message: str


class ReviewReport(BaseModel):
    pages: dict[str, list[Issue]]
    passed: bool
    review_warning: str | None = None


def review_pages(pages: dict[str, str], spec: DesignSpec, files: dict[str, str]) -> ReviewReport:
    definitions = page_paths(spec, files)
    shared = check_tokens(spec, files)
    results = {}
    for path, source in pages.items():
        page = definitions[path]
        issues = [*scan(source), *shared, *check_page(source, page, spec)]
        if not shared and all(kind != "security" for kind, _ in issues):
            issues.extend(browser_check(source, files[CSS], tailwind_config(spec),
                                        spec.pillars.call_to_action.primary_cta_text,
                                        [section.type for section in page.sections]))
        results[path] = [Issue(check=kind, message=message) for kind, message in issues]
    return ReviewReport(passed=bool(results) and not any(results.values()), pages=results)
