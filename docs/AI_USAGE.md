# How AI was used to build Jack

* **Claude (Claude Code) wrote the first drafts** of the playbook, the Apex action and its tests, the Agent Script, the chat page, the proxy, the diagram and these docs, working from the panel plan and the one-buyer-trust-gate repo.
* **Derick decided** the design questions: live web research through the Anthropic API, a custom chat page over the Agent API, the name "Jack, Architecture Advisor" with his own photo, and the three preloaded constraints.
* **Checked, not trusted:** every product claim in the playbook is tagged, and a Fact must carry a public source (CI enforces it). Agent API endpoints, Salesforce-managed Claude models and zero-copy partners were checked against Salesforce documentation on 2026-12-12.
* **Caught along the way:** a reserved Apex identifier (`type`) that would have failed the org compile, the same class of bug the trust-gate repo hit on its first deploy; the reserved-word check from that repo now runs here too.
* **At runtime, Claude is the research engine** behind Jack's Agentforce action. The presenter owns the final recommendation.
