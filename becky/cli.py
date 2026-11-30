"""
Becky — Terminal Chat (Phase 1)

Interactive terminal chat with Becky.
Usage: python -m becky.cli
"""

import sys
from becky.agent import BeckyAgent
from becky.audit_log import log_event


def print_banner():
    """Print a welcome banner with setup info."""
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║                                                          ║")
    print("║   🤖  Hey! I'm Becky, your personal AI assistant.       ║")
    print("║       Powered by Ollama — 100% local & free!             ║")
    print("║                                                          ║")
    print("║   Talk to me! I can find, search, and read your files.   ║")
    print("║   Say 'thanks becky' or 'quit' to end our chat.         ║")
    print("║   Say 'reset' to start a fresh conversation.             ║")
    print("║                                                          ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()
    print("📂 Read-only folders are configured in becky/config.py")
    print()


def main():
    """Run the interactive terminal chat."""
    print_banner()

    # Check if Ollama is running
    try:
        import ollama
        ollama.list()
    except Exception:
        print("❌ Ollama is not running!")
        print("   Start it with: ollama serve")
        print("   Or open the Ollama app from your Applications folder.")
        sys.exit(1)

    agent = BeckyAgent()
    log_event("session_start", {"mode": "terminal"})
    print("Becky: Hey! What can I help you with?\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nBecky: See you later! 👋")
            break

        if not user_input:
            continue

        # Exit commands
        if user_input.lower() in ("thanks becky", "quit", "exit", "bye"):
            print("\nBecky: Anytime! Catch you later. 👋\n")
            log_event("session_end", {"reason": "user_exit"})
            break

        # Reset conversation
        if user_input.lower() == "reset":
            agent.reset()
            print("\nBecky: Fresh start! What's up?\n")
            continue

        # Chat with Becky
        try:
            print("\nBecky: (thinking...)", end="\r", flush=True)
            reply = agent.chat(user_input)
            print(f"Becky: {reply}\n")
        except Exception as e:
            log_event("error", {"type": type(e).__name__})
            print(f"\nBecky: The local AI request failed ({type(e).__name__}).\n")


if __name__ == "__main__":
    main()
