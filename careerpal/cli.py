"""Chat in the terminal:  python -m careerpal.cli --user me"""
import argparse

from . import llm
from .agent import Agent
from .memory import Memory


def main():
    p = argparse.ArgumentParser(description="Chat with CareerPal in the terminal.")
    p.add_argument("--user", default="me", help="memory profile name (preferences are saved per user)")
    p.add_argument("--prompt", default="v2", choices=["v1", "v2"])
    a = p.parse_args()

    agent = Agent(llm.get_client(), Memory(a.user), a.prompt)
    print("CareerPal (type 'prefs' to see saved preferences, 'quit' to exit)")
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.lower() in {"quit", "exit"}:
            break
        if not text:
            continue
        print(agent.preferences_json() if text.lower() == "prefs" else f"bot> {agent.chat(text)}")


if __name__ == "__main__":
    main()
