# Jack, Architecture Advisor

![Change one constraint. Jack tells you how the architecture adapts.](docs/media/hero.png)

### Change one constraint. Jack tells you how the architecture adapts.

An Agentforce agent that researches with Claude, live, grounded in the plan. Every claim comes back tagged Fact, Assumption or Synthetic.

## The scenario

This is the companion to [one-buyer-trust-gate](https://github.com/derickafrica-ara/one-buyer-trust-gate). That repo designs how S&P Global's four division websites (**Ratings**, **Market Intelligence**, **Energy (Platts)** and **Indices**), each with its own Salesforce org and its own AI sales agent, recognize the same buyer without leaking one division's data to another.

An architecture review always ends with the same move: the panel changes a constraint. *What if Ratings has to live in its own org and share nothing? What if there's no Snowflake? What if compliance says Claude only?* A good architect answers in minutes: what changes, what stays, what it costs, and which go/no-go gate it touches.

Jack is that second opinion, on screen. You type the changed constraint in plain words. Jack, an Agentforce agent, calls Claude through a Salesforce Named Credential. Claude searches public sources, starting from the architecture plan, and Jack answers in the same shape every time.

> S&P Global is a public company used as a realistic scenario. All data is synthetic or public; nothing comes from S&P systems or from any real Salesforce deal.

## What Jack is

Jack gives every answer the same seven parts:

* **Recommendation:** one sentence.
* **In plain terms:** one analogy a CRO would follow.
* **What changes / What stays:** short bullets, each tagged **Fact** (with a public source), **Assumption** (to verify) or **Synthetic** (made up for the demo).
* **Tradeoff, New risk, Exit criterion touched:** the cost, what could now go wrong, and which gate in the trust-gate [HANDOFF.md](https://github.com/derickafrica-ara/one-buyer-trust-gate/blob/main/HANDOFF.md) moves.

Watch the 53-second overview:

https://github.com/user-attachments/assets/2c825637-72dc-4c0e-889f-4fb6865cc9bc

## Who it's for

* **Salesforce architects** who want an Agentforce agent that does real work through an Apex action and a Named Credential, not just a chat demo.
* **Agentforce builders** looking for a clean pattern to call an outside model (here Claude with web search) from an agent, with the key kept out of code and a soft failure when the call can't run.
* **Anyone presenting an architecture** who wants a live, honest second opinion: grounded in their own plan, with sources, and clear about what is assumed.

## Why download it

* **It runs with no keys and no org.** `make run-offline` serves the chat page with the prepared answers.
* **It's real Agentforce when you want it.** One Apex action, one credential, one agent: deploy it to a free Developer Edition in about 30 minutes.
* **It never goes silent.** Agentforce first, then Claude directly, then the offline playbook, and the chat shows which one answered.
* **It's easy to extend.** A new constraint is a YAML entry; a new model is a Custom Metadata setting.

---

## Run it in 60 seconds

```bash
git clone https://github.com/derickafrica-ara/jack-architecture-advisor && cd jack-architecture-advisor
make run-offline      # creates .venv, installs, serves http://localhost:8010
```

Open **http://localhost:8010**, click Jack's bubble or one of the constraint cards. Keyboard: `J` opens the chat, `W` widens it, `R` starts over, `Esc` closes. Click the mode pill in the chat header to switch paths.

| Prepared constraint | Jack's position in one line |
| --- | --- |
| Ratings moves to its own org with no data sharing | Take Ratings out of the shared identity graph, keep account-level recognition through MDM, and route Ratings research leads to Market Intelligence, which sells RatingsDirect |
| Snowflake is removed | Re-point zero copy to another lakehouse if there is one; if not, bring entitlement flags in through MuleSoft on a schedule and fail closed when stale |
| Only Claude may be used | Run every agent on Salesforce-managed Claude and replace the GPT challenger with a Claude-versus-Claude challenger |

Ask anything else and Jack reasons from the baseline architecture instead (live paths only).

![Jack for Architecture](docs/img/jack-hero.png)

![Jack redrawing the blueprint for the Snowflake constraint](docs/img/jack-studio.png)

![How Jack is built on Agentforce + Claude](docs/img/jack-built-on-agentforce.png)

---

## What's in the box

| Piece | What it does |
| --- | --- |
| `playbook/` | The source of Jack's knowledge: `baseline.yaml` (the architecture, trust boundaries, ADRs and exit criteria), `constraints.yaml` (eight prepared constraints: the three chosen for the panel plus five rehearsed changes from the plan, every claim tagged) and `system_prompt.md` (the answer format). |
| `force-app/` | The Salesforce side: the `Research with Claude` Apex action and its tests, the playbook as a static resource, the model settings as Custom Metadata, the `Anthropic_API` Named and External Credentials, a least-privilege permission set, and the agent (`Jack_Architecture_Advisor`, Agent Script). |
| `web/` | "Jack for Architecture" in the Salesforce Lightning look: a hero with Jack (a robot panda) and his crew (Dot the owl for data, Warden the armadillo for trust, Orbit the otter for models, Link the octopus for integration), then a studio with the chat, an **Agentforce run** strip that lights up each step the answer took (agent, topic, Apex action, Named Credential, Claude, reply), and a live blueprint that shows what changes, what stays and the new risk. Characters and background were generated with Gemini (Nano Banana Pro) from Derick's panda design. Derick's photo is the human architect on call. |
| `server/` + `jack/` | A small FastAPI proxy that keeps secrets out of the browser and picks the path: Salesforce Agent API, Apex REST (if the org can't run agents), Claude direct, or offline. |
| `tests/` | 35 tests: every claim tagged, every Fact sourced, the matcher, the offline format, the server's fallback, Python and Apex in step, no keys in the repo. |
| `scripts/` | `org_key.sh` stores your Anthropic key in the org with hidden input; `build_playbook.py` regenerates the static resource; the Apex reserved-word check from the trust-gate repo. |
| `media/` | Sources for the diagram, the hero and the overview video, plus the voiceover script. |
| `docs/` | The agent card, the architecture, setup, the 10-minute run of show, and how AI was used. |

---

## How it works

![How a question becomes a recommendation](docs/img/jack-architecture.png)

```mermaid
flowchart LR
  subgraph LAP["Presenter laptop"]
    UI["Chat page<br/>Jack's avatar"]
    PX["Local proxy<br/>secrets in env only"]
  end
  subgraph SFDC["Salesforce org"]
    API["Agent API"]
    AG["Agentforce agent<br/>Jack_Architecture_Advisor"]
    ACT["Apex action<br/>Research with Claude"]
    PB["Playbook<br/>static resource"]
    NC["Named + External Credential<br/>Anthropic_API"]
  end
  subgraph ANT["Anthropic"]
    CL["Claude Messages API<br/>claude-opus-5-5"]
    WS["Web search"]
  end
  UI --> PX -- "client credentials" --> API --> AG --> ACT
  PB --> ACT
  ACT -- "callout:Anthropic_API" --> NC --> CL --> WS
  PX -. "backup 1: Apex REST, same action code" .-> ACT
  PX -. "backup 2: same prompt" .-> CL
  PX -. "last resort" .-> OFF["Offline playbook"]
```

In plain terms:

1. You type the changed constraint. The chat page sends it to the local proxy, which holds the Salesforce secret, so the browser never does.
2. The proxy opens a session with the Agentforce agent through the Agent API.
3. Jack routes the question to its architecture advisor topic and runs one action, **Research with Claude**.
4. The Apex action matches the question to a prepared constraint, if one fits, and builds the prompt from the playbook.
5. The callout goes through the `Anthropic_API` Named Credential, which adds your key from the External Credential. The key is never in Apex, a prompt or a log.
6. Claude searches public sources, keeps or corrects the prepared position, and answers in the fixed format with every claim tagged.
7. If the callout fails, the action returns the prepared answer and says so. If the agent can't run (for example the agent user is missing a permission set), the proxy calls the same Apex service through the `jack/advise` REST endpoint, so Salesforce and Claude still answer. If the org is down, the proxy calls Claude directly; if the network is down, it answers from the playbook.

The full write-up is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## What it proves

| Question | How it's tested | Result |
| --- | --- | --- |
| Is every claim honest about how sure it is? | Every claim in the playbook needs a tag; every Fact needs a public source | Enforced in CI |
| Do the org and the laptop pick the same constraint and send the same prompt? | Python and Apex share one static resource; tests pin the matcher rule and the prompt shape in both | Enforced in CI |
| Does the key stay out of code? | The Apex test fails if Apex sets `x-api-key`; a test scans the repo for key patterns | Enforced in CI |
| What if Claude can't be reached? | Apex test with a 401 from the mocked callout; server test with no org configured | The prepared answer comes back, labeled as prepared |
| Will the Apex compile in a real org? | Every class parsed with the Apex parser; reserved-word check (it caught `type`) | Parses clean, and deployed and running in a live Developer Edition org since 2026-12-12 (agent v8). |

---

## Run it in Salesforce

You need a free [Developer Edition](https://developer.salesforce.com/signup) with Einstein and Agentforce turned on, the `sf` CLI, and an Anthropic API key. The same org as one-buyer-trust-gate works.

```bash
sf org login web --alias trustgate     # log in as the admin (your signup username)
make org-deploy                        # Apex, playbook, settings, credentials, permission set
make org-key                           # paste your Anthropic key; input hidden, never written to disk
make org-check                         # one live Claude call from Apex: expect mode=CLAUDE
make org-agent-user                    # agent user gets Jack Advisor Agent + Agentforce Service Agent User
make org-agent                         # validate and publish the agent (or deploy it for a Builder publish)
```

Then `make run`: the chat page talks to the published agent through your `sf` login, no extra app. For a hosted page, use the Agent API with an External Client App. Step by step, including entering the key through Setup instead: [docs/SETUP.md](docs/SETUP.md).

| Also | Command |
| --- | --- |
| Tests | `make test` |
| Everything CI runs | `make check` |
| Claude direct, no org | `ANTHROPIC_API_KEY=... make run MODE=direct` |
| After editing `playbook/*.yaml` | `make playbook`, then `make org-deploy` |
| Apex tests in the org | `make org-test` |

---

## What's real and what's still to verify

| Real and runnable | Measured in a live org, 2026-12-12 | Still an assumption |
| --- | --- | --- |
| The playbook and its rules, the chat page, the proxy and its paths, the offline answers, the Apex action with mocked-callout tests, the Claude request (model, effort, web search, refusal fallback) | The published agent (v8) answered 12 of 12 test asks with a researched Recommendation and sources, in about 20 seconds each. In 2 of 12 the agent's last step refused to relay the research; the page caught it and answered through Apex REST in about 32 seconds. Details in [docs/RUN_OF_SHOW.md](docs/RUN_OF_SHOW.md). | Answer quality on a constraint that is not one of the three prepared ones; that web search limited to primary-source domains (`playbook/sources.yaml`) always finds enough |

---

## More detail

* [docs/JACK.md](docs/JACK.md): the agent card: what Jack answers, the format, the guardrails
* [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the diagram, the live path, and why it's built this way
* [docs/SETUP.md](docs/SETUP.md): Developer Edition setup, the key, the agent, the Agent API
* [docs/RUN_OF_SHOW.md](docs/RUN_OF_SHOW.md): the 10-minute changed-constraint round, beat by beat
* [docs/AI_USAGE.md](docs/AI_USAGE.md): where AI helped build this, and what was checked
* [media/overview/voiceover-script.txt](media/overview/voiceover-script.txt): the ElevenLabs script for the overview video (voice: Charlie - Deep, Confident, Energetic)
