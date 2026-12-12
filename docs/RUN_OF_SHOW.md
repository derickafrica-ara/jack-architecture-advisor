# The changed-constraint round with Jack (minutes 45 to 55)

**The spine:** "You changed a constraint. Here is what moves, what stays, what it costs, and which gate it touches. And here is how sure I am, line by line."

**Setup before the panel:** `make run` (drives the published agent through your `sf` login; the pill reads Agentforce + Claude), the chat page open at `localhost:8010`, the walkthrough open on its diagram, and `HANDOFF.md` open on the exit criteria. Rehearse once with `make run-offline` so a network failure costs nothing.

| Time | Beat | What you do | The line to land |
| --- | --- | --- | --- |
| 0:00 to 0:30 | Hear the constraint | Repeat it back in one sentence. Ask one clarifying question if it's ambiguous. | "So the change is X." |
| 0:30 to 0:45 | Start Jack, don't wait | Type the constraint in the panelist's words (or click a card) and turn back to the room. An answer takes 20 to 30 seconds. | "I'll give you my answer, and I've asked for a second opinion while I talk." |
| 0:45 to 2:15 | **Answer it yourself first** | On the walkthrough diagram: what moves, what stays, what it costs, which gate it touches. | "Three things change, the gate doesn't." |
| 2:15 to 4:30 | Check yourself against Jack | Read Jack's recommendation aloud. Point at one tagged Fact and its source, and one Assumption. | "Jack is an Agentforce agent calling Claude through a Named Credential, with web search, grounded in my plan. Every line is tagged." |
| 4:30 to 6:30 | Own the difference | Say where you and Jack agree and where you don't. If the research corrected you, say so. | "Here's where I'd push back on Jack…" or "Jack found something I'd missed…" |
| 6:30 to 8:30 | Tie to the handoff | Open `HANDOFF.md` and point at the exit criterion that moves. | "The gate that moves is recall; precision and leakage don't." |
| 8:30 to 10:00 | Close | One sentence: what you'd change in the plan, and what you'd verify first. | "Recommendation stands with one change: …" |

Why this order: the panel is scoring how *you* adapt. Jack is the second opinion, not the first. It also removes the silent wait.

**Prepared constraints (8):** Ratings in its own org, no Snowflake (also covers Databricks), Claude only, a division is divested, EU data residency, budget cut in half, a division refuses to share, traffic grows tenfold. Anything else goes to Claude with no playbook entry.

## If they push

* **"Is that answer scripted?"** Ask them for any other constraint and type it. Unprepared constraints go to Claude with no playbook entry, and the meta line under the answer shows `playbook:` is blank.
* **"Why not a Salesforce-managed model?"** Live web search. Under a no-external-LLM rule, Jack switches to Salesforce-managed Claude through the Models API and loses web search. Jack will tell you that itself if you ask the Claude-only constraint.
* **"Where's the key?"** In the External Credential, as an encrypted parameter. Show Setup > Named Credentials. It's never in Apex, a prompt or a log.
* **"What if Claude is wrong?"** The format makes uncertainty visible, the playbook anchors it, and the presenter owns the final call. Jack advises; the architect decides.

## Measured on 2026-12-12 (trustgate, agent v8)

* 12 of 12 test asks (3 each: Ratings, no Snowflake, Claude only, MDM slips) came back with a researched Recommendation and readable sources.
* Agentforce path: about 20 s per answer. In 2 of 12 the agent's last step refused to relay the research; the page caught it and answered through Apex REST in about 32 s. The pill then reads Salesforce + Claude.
* Want it fast and fully predictable on the day? `make run MODE=apex`: same Apex research and key handling, no agent reasoning step, about 14 s. You lose "Agentforce is running" on screen.

## Backup

If the agent fails, click the mode pill to Salesforce + Claude (same Apex action over REST, say "the Agentforce routing step is skipped, the research and the key handling are the same"). If the org fails, Claude direct; if the network fails, Offline. The offline answers are the prepared playbook, word for word.
