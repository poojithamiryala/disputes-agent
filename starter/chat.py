"""Bare starter: a terminal chat wired to the mock systems. It works, and it's deliberately plain.

Everything that makes it a good disputes agent is yours to design: the instructions, the flow, the
handoff note, the credit union setup. Replace or rewrite any of this, in any language or framework.

    pip install -U anthropic
    ant auth login            # or: export ANTHROPIC_API_KEY=...
    python starter/chat.py    # run from the kit folder

Commands while chatting: /time 2026-08-29T22:40:00-05:00 moves the clock, /log shows tool calls,
/out shows texts, emails and handoffs, /save file.md writes the transcript, /quit ends.
"""
import json, os, sys

import anthropic

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mock.systems import Systems  # noqa: E402

KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def load_env(path):
    """Read KEY=value lines from .env. Real environment variables win; empty values are skipped
    so a blank ANTHROPIC_API_KEY doesn't shadow an `ant auth login` sign-in."""
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if value and key not in os.environ:
            os.environ[key] = value


load_env(os.path.join(KIT, ".env"))
MODEL = os.environ.get("DISPUTES_MODEL", "claude-haiku-5-5")
EFFORT = os.environ.get("DISPUTES_EFFORT", "low")
TOOLS = json.load(open(os.path.join(KIT, "mock", "tools.json"), encoding="utf-8"))
SYSTEM_TEXT = open(os.path.join(KIT, "prompts", "system.md"), encoding="utf-8").read()
# Stable prefix (tools + system) gets its own cache breakpoint so every conversation reuses it.
SYSTEM = [{"type": "text", "text": SYSTEM_TEXT, "cache_control": {"type": "ephemeral"}}]


def main():
    systems = Systems()
    client = anthropic.Anthropic()
    phone = input("Which phone is calling? (last 4 digits, see data/members.json): ").strip()
    messages, transcript = [], [f"Caller phone ends {phone}. Clock {systems.now.isoformat()}.", ""]
    print("Connected. Type as the member.\n")
    while True:
        text = input("member> ").strip()
        if text in ("/quit", "/exit"):
            break
        if text.startswith("/time "):
            systems.set_now(text.split(" ", 1)[1]); print("clock:", systems.now.isoformat()); continue
        if text == "/log":
            print(json.dumps(systems.audit_log, indent=2)); continue
        if text.startswith("/save "):
            path = text.split(" ", 1)[1]
            out = {"texts": systems.texts, "emails": systems.emails, "handoffs": systems.handoffs}
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n\n".join(transcript) + "\n\n## Texts, emails and handoffs\n\n```json\n"
                        + json.dumps(out, indent=2, ensure_ascii=False) + "\n```\n")
            print("saved", path); continue
        if text == "/out":
            print(json.dumps({"texts": systems.texts, "emails": systems.emails, "handoffs": systems.handoffs}, indent=2, ensure_ascii=False)); continue
        context = f"[caller phone ends {phone}; now {systems.now.isoformat()}]"
        turn_start = len(messages)
        messages.append({"role": "user", "content": f"{context}\n{text}"})
        transcript.append(f"**Member:** {text}")
        while True:
            response = client.messages.create(
                model=MODEL,
                max_tokens=16000,
                system=SYSTEM,
                tools=TOOLS,
                messages=messages,
                output_config={"effort": EFFORT},
                cache_control={"type": "ephemeral"},  # automatic breakpoint on the growing conversation
            )
            u = response.usage
            print(f"  [tokens in={u.input_tokens} cache_write={u.cache_creation_input_tokens} "
                  f"cache_read={u.cache_read_input_tokens} out={u.output_tokens}]")
            if response.stop_reason == "refusal":
                print("agent> [the model declined this turn]")
                del messages[turn_start:]  # roll the whole turn back so the history stays valid
                transcript.append("*[model declined this turn]*")
                break
            messages.append({"role": "assistant", "content": response.content})
            said = " ".join(b.text for b in response.content if b.type == "text").strip()
            if said:
                print("agent>", said)
                transcript.append(f"**Agent:** {said}")
            calls = [b for b in response.content if b.type == "tool_use"]
            if not calls:
                break
            results = []
            for call in calls:
                out = systems.call(call.name, call.input)
                transcript.append(f"`{call.name}({json.dumps(call.input, ensure_ascii=False)})` -> `{json.dumps(out, ensure_ascii=False)}`")
                results.append({"type": "tool_result", "tool_use_id": call.id, "content": json.dumps(out),
                                "is_error": "error" in out})
            messages.append({"role": "user", "content": results})


if __name__ == "__main__":
    main()
