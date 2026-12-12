# The changed-constraint round with Jack (minutes 45 to 55)

**The spine:** "You changed a constraint. Here is what moves, what stays, what it costs, and which gate it touches. And here is how sure I am, line by line."

**Setup before the panel:** `make run` (drives the published agent through your `sf` login; the pill reads Agentforce + Claude), the chat page open at `localhost:8010`, the walkthrough open on its diagram, and `HANDOFF.md` open on the exit criteria. Rehearse once with `make run-offline` so a network failure costs nothing.

| Time | Beat | What you do | The line to land |
| --- | --- | --- | --- |
| 0:00 to 0:45 | Hear the constraint | Repeat it back in one sentence. Ask one clarifying question if it's ambiguous. | "So the change is X. Let me get a second opinion, live." |
| 0:45 to 2:30 | Ask Jack | Type the constraint in the panelist's words (or click an example). An answer takes about 20 seconds; fill it by pointing at the mode pill and the thinking steps. | "Jack is an Agentforce agent. Its one action calls Claude through a Named Credential, with web search, grounded in my plan." |
| 2:30 to 5:00 | Read the answer | Read the recommendation and the analogy aloud. Walk What changes and What stays, pointing at the walkthrough diagram for each component. | "Every line is tagged. Facts have sources; assumptions are what I'd verify in week one." |
| 5:00 to 7:00 | Own it | Say whether you agree. If Jack's research corrected the prepared position, say so: that's the point of researching live. | "Here's where I'd push back on Jack…" or "Jack found something I'd missed…" |
| 7:00 to 9:00 | Tie to the handoff | Open `HANDOFF.md` and point at the exit criterion Jack named. | "The gate that moves is recall; precision and leakage don't." |
| 9:00 to 10:00 | Close | One sentence: what you'd change in the plan, and what you'd verify first. | "Recommendation stands with one change: …" |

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
