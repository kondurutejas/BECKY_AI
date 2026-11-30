"""
Becky — Agent Core (Ollama — 100% local & free)

Tool-use loop with model routing using Ollama.
- Fast model for quick commands (find, list, read, simple questions)
- Smart model for multi-step or reasoning-heavy requests
- Inference runs locally after Ollama and the models are installed
"""

import ollama

from becky.config import MODEL_SMART, MODEL_FAST
from becky.prompts import SYSTEM_PROMPT
from becky.audit_log import log_event
from becky.tools.files import TOOL_FUNCTIONS, TOOL_HANDLERS


# ── Model Router ─────────────────────────────────────────────────────

# Keywords that suggest a simple / quick task → fast model
_QUICK_KEYWORDS = [
    "list", "find", "search", "show", "open", "read", "what is", "what's",
    "where", "how many", "check", "get", "look", "tell me",
]

def _choose_model(user_message: str) -> str:
    """
    Simple router: fast model for short/simple commands, smart model for complex ones.
    """
    msg_lower = user_message.lower().strip()

    # Short messages with quick keywords → fast model
    if len(msg_lower.split()) <= 15 and any(kw in msg_lower for kw in _QUICK_KEYWORDS):
        model = MODEL_FAST
    else:
        model = MODEL_SMART

    # Only record the selected model. User prompts can contain sensitive text.
    log_event("model_choice", {"model": model})
    return model


# ── Agent Class ──────────────────────────────────────────────────────

class BeckyAgent:
    """
    The main conversation agent. Manages the tool-use loop with Ollama.
    """

    def __init__(self):
        self.conversation: list[dict] = []

    def chat(self, user_message: str) -> str:
        """
        Send a message to Becky and get her reply.
        Handles multi-turn tool use automatically.
        """
        # Add system prompt on first message
        if not self.conversation:
            self.conversation.append({
                "role": "system",
                "content": SYSTEM_PROMPT,
            })

        self.conversation.append({
            "role": "user",
            "content": user_message,
        })

        model = _choose_model(user_message)

        # Tool-use loop: keep going until the model gives a final text reply
        max_iterations = 10  # Safety cap
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            log_event("api_call", {"model": model, "iteration": iteration})

            response = ollama.chat(
                model=model,
                messages=self.conversation,
                tools=TOOL_FUNCTIONS,
            )

            message = response.message

            # Add the assistant's response to conversation
            # Keep Ollama's structured assistant message intact for the next turn.
            self.conversation.append(message)

            # If no tool calls, we have a final response
            if not message.tool_calls:
                return message.content or "(Becky had nothing to say.)"

            # Execute tool calls
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = tool_call.function.arguments

                log_event("tool_execution", {
                    "tool": tool_name,
                    "input_fields": sorted(tool_args.keys()),
                })

                handler = TOOL_HANDLERS.get(tool_name)
                if handler:
                    try:
                        result = handler(tool_args)
                    except Exception as e:
                        result = "The file tool failed. Please try a simpler request."
                        log_event("tool_error", {
                            "tool": tool_name,
                            "error_type": type(e).__name__,
                        })
                else:
                    result = f"Unknown tool: {tool_name}"

                # Send tool result back to the model
                self.conversation.append({
                    "role": "tool",
                    "tool_name": tool_name,
                    "content": str(result),
                })

            continue

        return "Becky hit the maximum number of steps. Try a simpler request."

    def reset(self):
        """Clear conversation history to start fresh."""
        self.conversation.clear()
        log_event("conversation_reset", {})
