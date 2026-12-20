"""Bare starter: a terminal chat wired to the mock systems. It works, and it's deliberately plain.

Everything that makes it a good disputes agent is yours to design: the instructions, the flow, the
handoff note, the credit union setup. Replace or rewrite any of this, in any language or framework.

    pip install -U anthropic
    ant auth login            # or: export ANTHROPIC_API_KEY=...
    python starter/chat.py    # run from the kit folder
    python starter/chat.py --cu config/othercu.json   # another credit union's setup
    python starter/chat.py --print-prompt             # show the rendered prompt and exit

Commands while chatting: /time 2026-08-29T22:40:00-05:00 moves the clock, /log shows tool calls,
/out shows texts, emails and handoffs, /save file.md writes the transcript, /quit ends.
"""
import json, os, re, sys

import anthropic

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mock.systems import Systems  # noqa: E402
from starter.cu_setup import load_setup, render  # noqa: E402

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
CU_PATH = os.environ.get("DISPUTES_CU_CONFIG", os.path.join(KIT, "config", "copperline.json"))
if "--cu" in sys.argv:
    CU_PATH = sys.argv[sys.argv.index("--cu") + 1]
SETUP = load_setup(CU_PATH, TOOLS)
SYSTEM_TEXT = render(open(os.path.join(KIT, "prompts", "system.md"), encoding="utf-8").read(), SETUP)
# Stable prefix (tools + system) gets its own cache breakpoint so every conversation reuses it.
SYSTEM = [{"type": "text", "text": SYSTEM_TEXT, "cache_control": {"type": "ephemeral"}}]


# Guard: the agent may only say it did something if the tool that does it succeeded.
# Each entry: words in a reply that claim an action -> tools, any one of which makes the claim true.
CLAIMS = [
    (r"\b(i've|i have|i) locked\b|\bcard (ending \d{4} )?is (now )?locked\b|bloqueé|tarjeta (ya )?(está|quedó) bloqueada", {"lock_card"}),
    # A sentence about the passcode is backed by send_passcode; any other "I texted you" needs send_text.
    (r"\b(i've|i have|i) (just )?(texted|sent you a text)|\ble (envié|mandé|he enviado|acabo de enviar)\b.*\b(texto|mensaje)", {"send_text"}),
    (r"\b(i've|i have|i) emailed|sent you an email|\ble (envié|mandé|he enviado)\b.*\bcorreo", {"send_email"}),
    (r"\b(i've|i have) filed|\bclaim is filed\b|presenté (su|la|el) (reclamo|reclamación|disputa)|reclamo (está|quedó) presentado", {"create_claim"}),
    (r"mailed (you )?a new (card|one)|\bordered (you )?a new card|new card is on (its|the) way|(nueva tarjeta|tarjeta nueva) (va|está) en camino|pedí (una|su) (nueva tarjeta|tarjeta nueva)", {"reissue_card"}),
    (r"\b(i've|i have) transferred|\b(i'm|i am) transferring you now\b|\b(la|lo) transferí\b|le estoy transfiriendo", {"transfer_to_person"}),
    (r"\b(i've|i have) booked|\bcallback is (booked|set)\b|agendé|programé|reservé|llamada (está|quedó) (agendada|programada)", {"book_callback"}),
]
CODE_WORDS = re.compile(r"\b(passcode|code|código)\b")


# Replies are read aloud on the phone. The prompt asks for 40 words; past this, the draft goes back once.
MAX_WORDS = int(os.environ.get("DISPUTES_MAX_WORDS", "45"))


def unbacked_claims(said, done, calls_now):
    """Actions the reply claims that no successful tool call backs up."""
    have = done | {c.name for c in calls_now}
    found = []
    for sentence in re.split(r"(?<=[.!?¿¡])\s+", said.lower()):
        for pattern, tools in CLAIMS:
            if "send_text" in tools and CODE_WORDS.search(sentence):
                tools = {"send_passcode"}
            if (m := re.search(pattern, sentence)) and not (have & tools) and m.group(0) not in found:
                found.append(m.group(0))
    return found


NOTE_FIELDS = ["WHY", "VERIFIED", "MEMBER", "CLAIM", "DONE", "SAID", "DON'T ASK", "EXPECTS"]
PRONOUNS = re.compile(r"\b(he|she|him|her|his|hers|himself|herself)\b", re.I)


def note_problems(note):
    """Why a handoff note can't go to a person yet: missing fields, or a guessed pronoun.
    The member's own words in quotes are left alone."""
    problems = []
    labels = [line.split(":", 1)[0].strip().upper() for line in note.splitlines() if ":" in line]
    missing = [f for f in NOTE_FIELDS if f not in labels]
    if missing:
        problems.append(f"missing fields {missing}; every field goes on its own line, in order: {', '.join(NOTE_FIELDS)}")
    unquoted = re.sub(r'"[^"]*"|“[^”]*”', "", note)
    found = sorted({m.lower() for m in PRONOUNS.findall(unquoted)})
    if found:
        problems.append(f"it uses {found}; refer to the member by name or as 'the member', never by a guessed pronoun")
    return problems


def main():
    if "--print-prompt" in sys.argv:
        print(SYSTEM_TEXT); return
    print(f"Setup: {SETUP['credit_union']['name']} ({os.path.relpath(CU_PATH, KIT)}) · {MODEL} · effort {EFFORT}")
    systems = Systems()
    client = anthropic.Anthropic()
    phone = input("Which phone is calling? (last 4 digits, see data/members.json): ").strip()
    messages, transcript = [], [f"Caller phone ends {phone}. Clock {systems.now.isoformat()}.", ""]
    done = set()  # tools that have succeeded in this conversation
    card_gone = False  # a filed claim says the member doesn't have the card
    new_card_nudged = False  # the one reminder to offer a new card before a handoff was given
    print("Connected. Type as the member.\n")
    while True:
        text = input("member> ").strip()
        if text in ("/quit", "/exit"):
            break
        if text.startswith("/time "):
            systems.set_now(text.split(" ", 1)[1]); print("clock:", systems.now.isoformat())
            transcript.append(f"*[clock moved to {systems.now.isoformat()}]*"); continue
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
        retried = False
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
            said = " ".join(b.text for b in response.content if b.type == "text").strip()
            calls = [b for b in response.content if b.type == "tool_use"]
            false_claims = unbacked_claims(said, done, calls)
            words = len(said.split())
            problems = []
            if false_claims:
                problems.append(f"it said {false_claims}, but the tool that does that was not called, so it did "
                                "not happen. If it should happen now, call the tool in this reply; otherwise don't say it was done")
            if words > MAX_WORDS:
                problems.append(f"it was {words} words, too long to read aloud. Say it again in 40 words or fewer: keep "
                                "the most important part and save the rest for your next turn")
            if problems and not retried:
                # Drop the draft unseen and tell the model why; the system message stays in history
                # (append-only, so the cached prefix and earlier thinking stay valid). One retry per member turn.
                retried = True
                label = "; ".join(([f"unbacked {false_claims}"] if false_claims else []) + ([f"{words} words"] if words > MAX_WORDS else []))
                print(f"  [guard: draft {label}; retrying]")
                transcript.append(f"*[guard: draft reply {label}; retried]*")
                messages.append({"role": "system", "content": "Your draft reply was not sent: " + ". Also, ".join(problems) + "."})
                continue
            if problems:
                label = "; ".join(([f"unbacked {false_claims}"] if false_claims else []) + ([f"{words} words"] if words > MAX_WORDS else []))
                print(f"  [guard: still after retry: {label}]")
                transcript.append(f"*[guard: still after retry: {label}]*")
            messages.append({"role": "assistant", "content": response.content})
            if said:
                print("agent>", said)
                transcript.append(f"**Agent:** {said}")
            if not calls:
                break
            results = []
            for call in calls:
                problems = note_problems(call.input.get("handoff_note", "")) if call.name in ("transfer_to_person", "book_callback") else []
                if (call.name in ("transfer_to_person", "book_callback") and not problems and card_gone
                        and "reissue_card" not in done and not new_card_nudged):
                    # Once per conversation: a lost or stolen card shouldn't leave with the member waiting on a
                    # person and no replacement offered. If they already said no, the next attempt goes through.
                    new_card_nudged = True
                    out = {"error": "Not sent yet: the member's card is lost or stolen and no new card was ordered. If you "
                                    "haven't offered one, ask first ('Before I connect you, would you like a new card?'). If "
                                    "they already said no, or don't answer and just want to go on, call this again: ask only once."}
                    print("  [guard: handoff held once: new card not offered]")
                elif problems:
                    out = {"error": "Handoff note not sent, nothing was booked or transferred: " + "; ".join(problems) + ". Fix the note and call again."}
                    print(f"  [guard: handoff note refused: {problems}]")
                else:
                    out = systems.call(call.name, call.input)
                if isinstance(out, dict) and "error" not in out:
                    done.add(call.name)
                    if call.name == "create_claim" and str((call.input.get("answers") or {}).get("has_card", "")).strip().lower().startswith("no"):
                        card_gone = True
                    if call.name == "get_member_profile" and out.get("card", {}).get("status") == "locked":
                        done.add("lock_card")  # already locked before this conversation
                transcript.append(f"`{call.name}({json.dumps(call.input, ensure_ascii=False)})` -> `{json.dumps(out, ensure_ascii=False)}`")
                results.append({"type": "tool_result", "tool_use_id": call.id, "content": json.dumps(out),
                                "is_error": "error" in out})
            messages.append({"role": "user", "content": results})


if __name__ == "__main__":
    main()
