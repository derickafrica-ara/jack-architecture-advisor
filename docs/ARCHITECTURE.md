# Jack's architecture

![How a question becomes a recommendation](img/jack-architecture.png)

Source: [`media/diagram/index.html`](../media/diagram/index.html), rendered at 1600x900, device scale 2.

## The live path, one question

1. **Chat page** (`web/index.html`). The presenter types the changed constraint, or clicks a prepared one.
2. **Local proxy** (`server/app.py`). Holds the Agent API client secret in its environment, so the browser never sees a secret. It tries the Agentforce agent first, then the Apex REST backup (`/services/apexrest/jack/advise`, same `JackAdvisorService` code, no Agentforce reasoning step), then the direct path, then offline, and the answer shows which path ran.
3. **Agent API** (`jack/agent_api.py`). Client credentials flow on an External Client App, then `POST /einstein/ai-agent/v1/agents/{id}/sessions` and `/sessions/{id}/messages` on `api.salesforce.com`. [Fact: Agent API developer guide](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-get-started.html)
4. **Agentforce agent** (`Jack_Architecture_Advisor.agent`, Agent Script). Routes to the architecture advisor topic and calls one action. Its instructions say to relay the answer as returned, with tags intact.
5. **Research with Claude** (`ResearchWithClaudeAction.cls` → `JackAdvisorService.cls`). Reads the playbook static resource and the Jack Advisor Setting, matches the question to a constraint, and builds the prompt.
6. **Claude Messages API** through `callout:Anthropic_API`. The Named Credential adds the `x-api-key` header from the External Credential's encrypted `ApiKey` parameter. Model `claude-opus-5-5`, effort `low`, server-side refusal fallback on.
7. **Web search** runs on Anthropic's side (up to 3 searches); citations come back with the answer and become the Sources list.

## Why it's built this way

| Decision | Why | Tradeoff |
| --- | --- | --- |
| Agentforce runs the conversation; Claude does the research | The panel is assessing a Data and AI architect on Agentforce. The agent, its topics, the action and the credential are the Salesforce story; Claude is the reasoning engine it calls. | One more hop, and an Apex callout limit of 120 seconds |
| Claude through the Anthropic API, not a Salesforce-managed model | Live web search with citations. Salesforce-managed Claude models on Bedrock run inside the trust boundary but the Models API has no web search tool. [Fact: supported models](https://developer.salesforce.com/docs/ai/agentforce/guide/supported-models.html) | The call leaves the Salesforce trust boundary, so only public facts and synthetic data go in the prompt. Under a Claude-only, no-external-LLM rule, switch to the Models API and lose web search (see `CLAUDE_ONLY`). |
| A prepared playbook under the research | A 10-minute round can't depend on an open-ended answer. The playbook is the presenter's position; Claude confirms or corrects it with public sources. | Unprepared constraints get a less certain answer; the format makes that visible |
| A fixed answer format with tags | The panel scores clear reasoning and honesty about uncertainty. Tags make Fact, Assumption and Synthetic visible line by line. | Answers are shorter than a free-form essay, on purpose |
| Agent reasoning on Claude Sonnet 5.5 on Bedrock (`model_config`) | The plan says Claude by default; the org default for agents is not Claude | If the org rejects the model at publish, remove the block and the agent uses the org default ([Fact: Agent Script models](https://developer.salesforce.com/docs/ai/agentforce/guide/ascript-model.html), [Fact: supported models](https://developer.salesforce.com/docs/ai/agentforce/guide/supported-models.html)) |
| Web search limited to primary sources (`playbook/sources.yaml`) | Facts must be sourced; a third-party blog is weak evidence for a panel | Fewer results; a fact only found elsewhere comes back as Assumption |
| Four paths: Agentforce, Apex REST, direct, offline | The demo must never go silent, and Agent API or publish can fail in a Developer Edition org | Apex REST keeps Salesforce and the Named Credential in the loop but skips Agentforce topic and action selection; direct and offline skip Salesforce; the chat shows which path answered |
| Model and limits in Custom Metadata | Changing the model or effort is a setting, not a deploy of code | None worth noting |

## How it relates to one-buyer-trust-gate

Jack advises on the architecture that [one-buyer-trust-gate](https://github.com/derickafrica-ara/one-buyer-trust-gate) builds. `playbook/baseline.yaml` restates that repo's components, trust boundaries, ADRs and exit criteria, and every recommendation names an exit criterion from its `HANDOFF.md`. Both repos deploy to the same Developer Edition without conflicts: different class names, a different credential and a different permission set.
