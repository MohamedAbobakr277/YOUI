import logging
import os
import sys
import uuid
from typing import Any
from langchain_core.messages import HumanMessage
from app.agents.agent1.graph import build_youi_graph
from app.config.settings import get_settings


def _configure_logging(debug: bool = False) -> None:
    level = logging.DEBUG if debug else logging.ERROR
    logging.basicConfig(
        level=level,
        format="%(message)s",
    )
    logging.getLogger("youi").setLevel(level)


def _format_status_label(status: str) -> str:
    labels = {
        "approved": "Approved & Saved",
        "needs_review": "Saved (Flagged for Design Review)",
    }
    return labels.get(status, status or "Completed")


def _print_node_progress(node_name: str, update: dict[str, Any], max_attempts: int = 3) -> None:
    if node_name == "init_loop_state":
        print("  • Structuring your design specification...")
    elif node_name == "build_fingerprint":
        print("  • Generating design fingerprint...")
    elif node_name == "search_and_filter":
        count = update.get("candidate_count", 0)
        candidates = update.get("candidates", [])
        if count > 0 and candidates:
            top = candidates[0]
            pct = round(float(top.get("score", 0)) * 100, 1)
            print(f"  • Uniqueness check: found {count} similar design(s) (closest: {top.get('project_name')} at {pct}%)")
        else:
            print("  • Uniqueness check: no close matches found")
    elif node_name == "similarity_judge":
        judgment = update.get("judgment", {})
        if judgment.get("is_duplicate"):
            print("  • Design review: too close to an existing spec — refining for uniqueness...")
        else:
            print("  • Design review: unique design verified!")
    elif node_name == "increment_retry":
        attempt = update.get("attempt", 1)
        print(f"  • Regenerating variation (attempt {attempt}/{max_attempts})...")
    elif node_name == "persist_spec":
        print("  • Saved specification & embeddings to MongoDB")
    elif node_name == "google_docs":
        doc_id = update.get("google_doc_id", "")
        if doc_id:
            print(f"  • Created Google Doc ({doc_id})")
        else:
            print("  • Google Docs: skipped or failed (run with --debug for details)")
    elif node_name == "erpnext_sync":
        proj = update.get("erpnext_project_name", "")
        if proj:
            print(f"  • Synced to ERPNext ({proj})")
        else:
            print("  • ERPNext: skipped or failed (run with --debug for details)")


def run_cli(debug: bool = False) -> None:
    _configure_logging(debug=debug)

    settings = get_settings()
    if not settings.google_api_key:
        print("GOOGLE_API_KEY is not set. Copy .env.example to .env and add your keys first.")
        return

    graph = build_youi_graph()
    thread_id = f"cli-{uuid.uuid4().hex[:8]}"

    print("Welcome to YouI — your UI/UX Design Architect.")
    print("Describe your website or app idea, and I'll help design a tailored specification.")
    print("Commands: 'new' to start a fresh project, 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("\nGoodbye!")
            break
        if user_input.lower() == "new":
            thread_id = f"cli-{uuid.uuid4().hex[:8]}"
            print("\nStarted a fresh design session.\n")
            continue

        config = {"configurable": {"thread_id": thread_id}}
        print()
        try:
            is_complete = False
            printed_header = False
            for event in graph.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=config,
                stream_mode="updates",
            ):
                for node_name, update in event.items():
                    if not isinstance(update, dict):
                        continue
                    if node_name == "discovery_agent":
                        is_complete = bool(update.get("is_spec_complete", False))
                        if is_complete and not printed_header:
                            print("Processing your design specification:")
                            printed_header = True
                    else:
                        _print_node_progress(node_name, update)
        except Exception as exc:
            print(f"\nSorry, something went wrong: {exc}\n")
            continue

        result = graph.get_state(config).values
        response_text = (
            result.get("final_output") or result.get("agent_output", "")
            if is_complete
            else result.get("agent_output", "")
        )

        print(f"\nYouI:\n{response_text}\n")

        if is_complete:
            spec = result.get("spec", {})
            project_name = spec.get("project_name", "Untitled Project")
            status_label = _format_status_label(result.get("status", ""))
            spec_id = result.get("spec_id", "")
            attempts = result.get("attempt", 0)
            google_doc_id = result.get("google_doc_id", "")
            erpnext_project = result.get("erpnext_project_name", "")

            print("─" * 50)
            print(f"Project:   {project_name}")
            print(f"Spec ID:   {spec_id}")
            print(f"Status:    {status_label}")
            print(f"Attempts:  {attempts} regeneration(s)")
            print("Database:  MongoDB (design_specs & design_specs_vectors)")
            print(
                f"Document:  https://docs.google.com/document/d/{google_doc_id}/edit"
                if google_doc_id
                else "Document:  (not created)"
            )
            print(f"ERPNext:   {erpnext_project}" if erpnext_project else "ERPNext:   (not synced)")
            print("─" * 50 + "\n")


def run_api(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run("app.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    debug_flag = "--debug" in sys.argv or os.getenv("YOUI_DEBUG", "").strip() == "1"
    args = [arg for arg in sys.argv[1:] if arg != "--debug"]

    if args and args[0] == "api":
        port = int(args[1]) if len(args) > 1 else 8000
        run_api(port=port)
    else:
        run_cli(debug=debug_flag)
