# Copperline disputes agent

A terminal chat agent that takes a debit card dispute from "there's a charge I don't recognize" to a filed, complete claim, and hands off to a person only when it has a reason. Built on the kit's mock systems (unchanged) with Claude Haiku 5.5.

## Run it

```
pip install -r requirements.txt
ant auth login                      # or: cp .env.example .env and set ANTHROPIC_API_KEY
python3 starter/chat.py             # Copperline; asks which phone is calling (e.g. 4471)
```

`--cu config/other.json` runs another credit union's setup; `--print-prompt` shows the prompt the setup produces. In the chat: `/time <ISO>` moves the clock, `/log` tool calls, `/out` texts, emails and handoffs, `/save file.md` the transcript. Model, effort and the word limit are in `.env` (`DISPUTES_MODEL`, `DISPUTES_EFFORT`, `DISPUTES_MAX_WORDS`). The kit's original notes are in `docs/KIT_README.md`.

## What the agent does

**Finishes on its own.** Verifies the caller (passcode), checks for an existing claim first, and finds the charges they mean, reading back merchant, place, how the card was used and amount. Sorts out what isn't a dispute: charges the member recognizes once they hear the real merchant, gas pump holds, and pending charges that can't be filed yet. Locks the card the moment a charge is unauthorized (or right after verification if the card is lost) and reissues it if they want. Collects Copperline's whole checklist in the conversation, so no analyst has to call back. Files the claim with the right type (merchant disputes never go in as fraud) and the time the member first said a charge was wrong. Gives the claim number and ClaimDesk's date in approved wording, and texts it (email if no texting consent). Works the same in Spanish.

**Hands to a person, and why.** Only for what a person can do and the agent can't: money sooner when the member says money is tight (early return request or bridge loan), removing a phone-wallet device and reviewing security, stopping a merchant's future charges, a caller who can't be verified, or a member who asks. It finishes the claim first, then offers; it checks the live queue before quoting a wait, always offers a callback, uses the Spanish queue when open and says plainly when only English is available.

**Never does.** Decide a claim, promise money or an outcome, or talk about liability. Put conditions on an unauthorized claim (no police report, no calling the merchant first). Say or suggest "you made this purchase", or that a family member did it. Use a name before the caller is verified. Say it did something (locked, texted, filed, booked) unless the tool call succeeded: the chat checks every reply and holds back one that claims an action no tool call backs.

**The handoff note** is written by the agent every time, one field per line: WHY (the one thing to do), VERIFIED, MEMBER, CLAIM (with transactions, notice time, due dates), DONE, SAID (the member's words, including urgency), DON'T ASK, EXPECTS (on the line now, or callback at a time). See `transcripts/`.

## The credit union setup

`config/copperline.json`; the prompt (`prompts/system.md`) holds no Copperline values. A second credit union is a second file. The chat refuses to start if a section has no approver or a checklist field isn't one ClaimDesk accepts.

| Section | What it sets | Approved by |
|---|---|---|
| `credit_union` | Name, languages | Grace Holloway, Head of Operations |
| `verification` | Passcode attempts before handoff | Head of Operations |
| `card_protection` | New card delivery time | Card Services manager |
| `claims` | Lookback days, reporting window, try-merchant-first rule, checklist by claim type | Tasha Greene, Disputes Supervisor |
| `member_wording` | Exact date sentences (English, Spanish), phrases never said | Owen Adeyemi, Compliance |
| `money_sooner` | What a person can offer a member in hardship | Card Services and Lending managers |
| `handoffs` | Team name, default queue, language queues | Contact Center manager |
| `behaviors` | On/off switches: file claims, lock on unauthorized, offer new card, send confirmation, family-purchase options, money-sooner offer, device security offer, stop-merchant offer | Compliance can switch any off; switching on also needs that section's owner |

ClaimDesk's own settings (auto provisional credit, written confirmation, holidays) stay in `data/claimdesk_settings.json` with Card Services; the agent tells the member about a written confirmation form only if ClaimDesk returns a due date for one.

**Compliance rule 9 (not built).** Logging: every conversation would be stored with its tool calls and handoff notes, append-only, keyed by member and claim ID, under Copperline's record retention (the transcript `/save` writes is the shape). Switching off: every behavior compliance may need to stop is a `behaviors` switch. The setup is read when a conversation starts, so a changed switch applies to the next conversation with no code change; in production the file would sit in a config store compliance can edit directly, with the change logged, well inside an hour.

## Left out of this version

- **Changing or cancelling a callback.** The mock has no tool for it, so the agent asks for a time first and books once.
- **Claim status updates after filing** (Tasha: "nobody tells members where their claim is"). The agent answers status when asked and texts the confirmation, but doesn't send updates later; that needs ClaimDesk events.
- **Risk notes for analysts**, such as a brand-new account with large online charges. Rule 3 says the agent never suggests the member made the purchase, and deciding is the analyst's job, so the agent files without comment.
- **Voice.** Replies are written to be spoken (40 words, one topic per turn) but this is a text chat.

## Two things that went wrong, and what changed

1. **It said "I've locked your card" without locking it.** In Tanya's test the agent never called `lock_card`, then told her twice (once by text) that her card was locked. A prompt rule ("saying it is not doing it") makes it rarer but can't guarantee it, so the chat now checks every draft reply for claimed actions (locked, texted, emailed, filed, ordered a card, booked, transferred) against the tool calls that succeeded; an unbacked claim is held back and the model retries once. It has since caught a real case: the draft said "I've locked", the retry called `lock_card` first. A later check found two gaps, now fixed: the passcode text counted as proof for "I've texted you your claim number", and Spanish wording ("presenté su reclamo", "le envié un mensaje") wasn't checked.
2. **Replies ran long.** 14% of replies were over 40 words, up to 66, because the prompt asked for several things in one turn (claim, new card, hardship offer, wait time, callback choice). Telling it to be shorter didn't help. The prompt now puts one topic in each turn and splits every handoff into an offer, then the wait and callback choice; a reply over 45 words is sent back once as a safety net. Over 40 words dropped to 3% (longest 41), and the safety net hasn't been needed.

## Assumptions

Notice is the time of the member's message that first says a charge is wrong (the clock comes from the mock, never assumed). Charges older than the reporting window are still filed, with a note for the analyst. Copperline doesn't require written confirmation and hasn't turned on auto provisional credit. The mock systems are unchanged.

## Transcripts, AI logs, time

`transcripts/` has the four conversations (a: Jordan, b: Priya, c: Kevin, d: Sofia, in Spanish after the Spanish queue closed, handed to a callback). `transcripts/more/` has eleven more test conversations: the status of two existing claims, a gas pump hold, a parent's choice on a kid's game purchases, a duplicate in Spanish, a stolen-wallet transfer, a phone-wallet takeover, a new account's online charges, an unknown phone, a caller who can't be verified, and two reruns (Jordan, and Sofia in Spanish) after the reply check was fixed. AI logs are in `ai-logs/`. Time spent: 3.5hrs
