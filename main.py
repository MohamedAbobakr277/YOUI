import json
import uuid
from langchain_core.messages import HumanMessage
from config import get_settings
from graph import build_youi_graph


def run_cli() -> None:
    settings = get_settings()
    if not settings.google_api_key:
        print("GOOGLE_API_KEY is not set. Copy .env.example to .env and add your keys first.")
        return

    graph = build_youi_graph()
    thread_id = f"cli-{uuid.uuid4().hex[:8]}"

    print("YouI Discovery CLI started. Type 'new' for a new session or 'exit' to quit.")
    print(f"Active session: {thread_id}\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break
        if user_input.lower() == "new":
            thread_id = f"cli-{uuid.uuid4().hex[:8]}"
            print(f"\nStarted new session: {thread_id}\n")
            continue

        try:
            result = graph.invoke(
                {"messages": [HumanMessage(content=user_input)]},
                config={"configurable": {"thread_id": thread_id}},
            )
        except Exception as exc:
            print(f"\n[Error] {type(exc).__name__}: {exc}\n")
            continue

        print(f"\nYouI:\n{result.get('agent_output', '')}\n")

        if result.get("is_spec_complete"):
            print("=== Person 1 Pipeline Output ===")
            print(f"Spec ID: {result.get('spec_id', '')}")
            print(f"Fingerprint: {result.get('fingerprint_text', '')}")
            print("Structured Spec:")
            print(json.dumps(result.get("spec", {}), indent=2))
            print("================================\n")


if __name__ == "__main__":
    run_cli()
