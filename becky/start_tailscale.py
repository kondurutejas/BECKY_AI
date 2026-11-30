"""Start Becky's localhost server and show the manual Tailscale Serve step.

This helper does not run Tailscale commands or change Tailscale settings.
"""

from becky.server import main as start_server


def main() -> None:
    print("Becky will listen on localhost only.")
    print("In a second Terminal window, run: tailscale serve 8326")
    print("Tailscale Serve will show the HTTPS address available on your tailnet.")
    start_server()


if __name__ == "__main__":
    main()
