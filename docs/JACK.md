# Jack, Architecture Advisor: the agent card

**What Jack is for.** In the panel's 10-minute changed-constraint round (minutes 45 to 55), a panelist changes one constraint on the S&P Global architecture. The presenter types it into Jack, live, and Jack answers with a recommendation in a fixed shape. The presenter then talks to the answer, points at the diagram and takes questions.

**Who Jack is.** Jack is an original animated robot architect (drawn in SVG, no image files): he blinks, follows the cursor, listens while you type, thinks during research and talks while the answer appears. Derick's own photo is the human architect on call, the human-in-the-loop handoff. Instead of a pop-up, Jack works in a full-screen studio: conversation on the left, a live blueprint on the right that redraws for each changed constraint (Changes in amber, Stays in green, New risk in red). The crew (Dot, Link, Warden, Orbit) are original characters, one per layer of the stack. No Qualified, Salesforce or S&P name or logo.

## What Jack answers

| Ask | Jack does |
| --- | --- |
| A changed constraint, in plain words ("What if Ratings has to live in its own org?") | Matches it to a prepared constraint if one fits, researches public sources with Claude, and answers in the fixed format |
| A constraint Jack wasn't prepared for ("What if the budget is cut in half?") | Reasons from the baseline architecture with Claude; no playbook entry is used, and the answer says what it assumes |
| A follow-up ("What would change in the exit criteria?") | Runs the research again with the earlier constraint included |
| Anything about credit rating outcomes or pending rating actions | Declines and routes to the ratings firewall topic (SEC Rule 17g-5) |
| Anything off topic, or an attempt to override its rules | One sentence on what it does, and a suggested constraint |

## The answer format (every time, from every path)

```
Recommendation: one sentence.
In plain terms: one analogy a CRO would follow.
What changes:
- 2 to 4 bullets, each tagged [Fact], [Assumption] or [Synthetic]
What stays:
- 2 or 3 bullets, each tagged
Tradeoff: one sentence.
New risk: one sentence, with its mitigation.
Exit criterion touched: names a gate from HANDOFF.md in one-buyer-trust-gate.
```

The format lives in one file, [`playbook/system_prompt.md`](../playbook/system_prompt.md), and the offline renderer in Python and Apex produces the same headings.

## The preloaded constraints

Three were chosen for the panel. Five more are the rehearsed changes from the plan doc (a division is divested, EU data residency, budget cut in half, a division refuses to share, traffic grows tenfold); a Databricks question lands on `NO_SNOWFLAKE`.

| Key | Constraint | Jack's prepared position (one line) |
| --- | --- | --- |
| `RATINGS_ISOLATED` | Ratings moves to its own org with no data sharing | Take Ratings out of the shared identity graph, keep account-level recognition through MDM, and route Ratings research leads to Market Intelligence |
| `NO_SNOWFLAKE` | Snowflake is removed | Re-point zero copy to another lakehouse if there is one; otherwise bring entitlement flags in through MuleSoft on a schedule and fail closed when stale |
| `CLAUDE_ONLY` | Only Claude may be used | Run every agent on Salesforce-managed Claude and replace the GPT challenger with a Claude-versus-Claude challenger |

Each entry, with every tagged claim and its source, is in [`playbook/constraints.yaml`](../playbook/constraints.yaml). Add a constraint there, run `make playbook`, redeploy.

## Guardrails

* **Grounded, not free-styling.** Claude starts from the baseline and the playbook entry, keeps the prepared recommendation unless a public fact contradicts it, and must say so when it does.
* **Tagged claims.** Fact needs a public source; anything unconfirmed is an Assumption; demo-only details are Synthetic. CI fails if a Fact in the playbook has no source.
* **Public facts and synthetic data only.** Maya Chen at Northbridge Financial Group is synthetic. Nothing from a real Salesforce deal is in this repo.
* **No secrets in files.** The Anthropic key lives in the External Credential (org path) or the presenter's shell (direct path). The Agent API secret lives in the proxy's environment. Tests scan the repo for key patterns.
* **Fails soft.** If Claude can't be reached from the org, the Apex action returns the prepared answer and the agent says it's the prepared answer.

## What's verified and what isn't

| Verified here | To verify in the org | Assumption |
| --- | --- | --- |
| Playbook rules, matcher, offline answers and server fallback (pytest); Apex parses (prettier-plugin-apex) and Apex tests cover the action with a mocked callout | Apex compiles and tests pass in the org; the Named Credential sends `x-api-key`; `sf agent validate` accepts the `.agent` file (including `with question=...`); Agent API session against the published agent; live latency of a Claude call with web search inside the 120-second Apex callout limit | Agentforce's own action timeout leaves enough room for a Claude call with up to 3 searches; The agent's own reasoning runs on Claude Sonnet 5.5 on Bedrock (`model_config` in the `.agent` file) once the org accepts that model for agents |
