# Set up Jack in a Developer Edition org

About 30 minutes. Works in the same org as one-buyer-trust-gate (alias `trustgate`); set `ORG=myalias` to use another.

## 0. Before you start

* `sf` CLI (`npm install -g @salesforce/cli`), Python 3.11+, and this repo cloned on your Mac.
* Einstein and Agentforce turned on in Setup (these two switches have no API).
* Log the CLI in as the org **admin** (the signup username), not the Einstein Agent user: `sf org login web --alias trustgate`.

## 1. Deploy the metadata

```bash
make org-deploy
```

Deploys the Apex classes, the `JackPlaybook` static resource, the Jack Advisor Setting, the `Anthropic_API` External and Named Credentials, and the `Jack_Advisor_Agent` permission set, then assigns the permission set to you.

## 2. Store your Anthropic key

Get a key at console.anthropic.com > API Keys > Create Key, and set a monthly spend limit on its workspace. Then either:

**Option A (recommended):** `make org-key`. It asks for the key with hidden input and stores it on the External Credential through the Connect REST API. The key never touches a file or your shell history.

**Option B (Setup):**
1. Setup > Quick Find > **Named Credentials** > **External Credentials** tab > **Anthropic API**.
2. Under **Principals**, on the row **AnthropicKey**, choose **Edit**.
3. Under **Authentication Parameters**, click **Add**: name `ApiKey`, value your key. Save.
4. Setup > **Permission Sets** > **Jack Advisor Agent** > **External Credential Principal Access**: check that *Anthropic_API - AnthropicKey* is enabled.

Prove it works:

```bash
make org-check     # expect: JACK mode=CLAUDE model=claude-opus-5-5 constraint=NO_SNOWFLAKE error=null
```

`mode=OFFLINE_PLAYBOOK` with an error means the callout failed; the error names why (401 is the key, 404 is the URL).

## 3. Publish the agent

1. Run `make org-agent-user`. It finds the newest active Einstein Agent user (or takes `AGENT_USER=...`), assigns it **Jack Advisor Agent** and **Agentforce Service Agent User**, and writes its username into `default_agent_user` in the `.agent` file (a local change; don't commit it).
   * By hand: Setup > Users, profile *Einstein Agent User*; assign both permission sets; paste the username into the `.agent` file.
   * **Agentforce Service Agent User is required.** Without it, Commit Version, Preview and the Agent API fail with "Something went wrong". This is what broke the trust-gate agent in the same org on 2026-12-12.
2. Then `make org-agent`.
3. `make org-agent`. It validates, then publishes; if the CLI publish returns 404 (as it did in your org for the Platts agent), it deploys the bundle as metadata instead.
4. In Setup > **Agentforce Agents**, open **Jack, Architecture Advisor**, then **Publish** and **Activate**. Try it in the Builder preview: "What if Snowflake is removed?"

## 4. Connect the chat page

**Quickest: your sf CLI login.** With the agent published and active, run `make run` and open http://localhost:8010. The page drives the active published agent through `sf agent preview` (start, send, end) using the CLI's own login to `trustgate`; set `JACK_SF_ORG` for another alias. No External Client App, no secrets in the shell. Measured on 2026-12-12: about 3.5 s to open a session and about 23 s per answer, most of it Claude's web search.

**For a hosted page: the Agent API.** The steps below are only needed if the page must run without the CLI.

1. Setup > **External Client App Manager** > **New External Client App**. Name it *Jack Chat Page*. Enable OAuth with scopes `api`, `refresh_token, offline_access`, `chatbot_api` and `sfap_api`. Enable **Client Credentials Flow** and **Issue JWT-based access tokens for named users**. Callback URL: `https://localhost` (not used).
2. On the app's **Policies** tab, enable Client Credentials Flow and set **Run As** to your admin user.
3. Copy the consumer key and secret from **Settings > OAuth Settings > Consumer Key and Secret**.
4. Copy the agent's id: open the agent in Setup > Agentforce Agents; the id starting with `0Xx` is in the URL.
5. In a terminal (values stay in that shell only):

```bash
export SF_MY_DOMAIN=https://orgfarm-593f64c19c-dev-ed.develop.my.salesforce.com
export SF_CLIENT_ID=...  SF_CLIENT_SECRET=...  SF_AGENT_ID=0Xx...
make run            # http://localhost:8010
```

The mode pill in the chat header says **Agentforce + Claude** when the org path is live. Click it to cycle through the backup paths.

If the agent still can't run after `make org-agent-user` (Agent API, Commit Version, Preview or publish fail), leave `SF_AGENT_ID` unset and run `make run MODE=apex`. The page then calls `POST /services/apexrest/jack/advise` with the same client credentials token. The External Client App's **Run As** user needs the **Jack Advisor Agent** permission set (class access to `JackAdvisorRest` and principal access to the key). Check it with:

```bash
sf api request rest /services/apexrest/jack/advise --method POST --body '{"question":"What if Snowflake is removed?"}' -o trustgate
```

## Backup paths

| Path | Start it with | When |
| --- | --- | --- |
| Agentforce + Claude (CLI) | `make run` (uses your `sf` login) | The real demo on your laptop |
| Agentforce + Claude (Agent API) | `make run` with the four `SF_` variables | A hosted page |
| Salesforce + Claude (Apex REST) | `make run MODE=apex` with `SF_MY_DOMAIN`, `SF_CLIENT_ID`, `SF_CLIENT_SECRET` | The org can't run agents, but Apex and the Named Credential work |
| Claude direct | `ANTHROPIC_API_KEY=... make run MODE=direct` (or `ant auth login` first) | The org or the Agent API is down |
| Offline | `make run-offline` | No network at all. Prepared constraints only. |

## If something fails

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Commit Version, Preview or the Agent API say "Something went wrong" | Agent user lacks **Agentforce Service Agent User** | `make org-agent-user` |
| Builder Preview says "Live research is unavailable right now (…)" but `org-check` works | The callout fails as the agent user; the word in brackets is the exception type | `make org-trace`, ask Jack in Preview, `make org-logs`: the `JACK callout failed` line says why |
| Preview says some URLs were redacted by org policy | Source domains aren't Trusted URLs | `make org-trusted-urls` (Setup > Trusted URLs lists them) |
| Preview answers with no **Research with Claude** step in the trace, often starting "Live research is unavailable" | Builder is running an older agent version, not the repo's `.agent` file | Check the agent's description in Builder ends with the current "Build" marker; if not, open the Agent Script view, paste the repo file (`pbcopy < force-app/main/default/aiAuthoringBundles/Jack_Architecture_Advisor/Jack_Architecture_Advisor.agent`), save, activate |
| `org-check` shows `401` | Key missing or wrong on the principal | Rerun `make org-key` |
| The agent's Claude call falls back to the playbook (mode OFFLINE_PLAYBOOK) while `org-check` as admin works | Agent user can't read User External Credentials | Deploy the current permission set (it grants that read) and rerun `make org-agent-user` |
| `org-check` shows `We couldn't access the credential(s)` | Permission set lacks principal access | Step 2, item 4 |
| Header sent literally as `{!$Credential...}` | Named Credential lost "Allow formulas in HTTP header" | Redeploy with `make org-deploy` |
| Chat page says "Agentforce session failed" | Agent not active, wrong agent id, or the app lacks `chatbot_api`/`sfap_api` | Step 3 item 4, step 4 |
| An answer takes over a minute | Web search plus Opus at the edge of the callout limit | Set Max Searches to 1 or Effort to low in Custom Metadata > Jack Advisor Setting |
