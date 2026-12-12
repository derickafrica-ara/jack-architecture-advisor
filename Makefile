.PHONY: setup run run-offline test check playbook org-deploy org-key org-agent-user org-agent org-check org-trace org-logs org-trusted-urls org-test

PY ?= python3
ORG ?= trustgate
VENV := .venv
BIN := $(VENV)/bin
MODE ?= org
PORT ?= 8010

setup:            ## virtualenv + dependencies
	$(PY) -m venv $(VENV) && $(BIN)/pip install -q -r requirements-dev.txt

run: setup        ## chat page at http://localhost:8010 (MODE=org|cli|apex|direct|offline)
	JACK_MODE=$(MODE) JACK_SF_ORG=$${JACK_SF_ORG-$(ORG)} $(BIN)/uvicorn server.app:app --port $(PORT)

run-offline: setup  ## the chat page with no network at all
	JACK_MODE=offline $(BIN)/uvicorn server.app:app --port $(PORT)

playbook: setup   ## regenerate the static resource from playbook/*.yaml
	$(BIN)/python scripts/build_playbook.py

test: setup       ## playbook rules, matcher, offline answers, server fallback
	$(BIN)/pytest -q

check: test       ## everything CI runs (Python side)
	$(BIN)/python scripts/build_playbook.py --check
	$(BIN)/python scripts/check_apex_reserved.py
	bash -n scripts/org_key.sh

org-deploy:       ## deploy Apex, playbook, settings, credentials, permset to $(ORG)
	sf project deploy start --target-org $(ORG) --wait 20 \
	  --source-dir force-app/main/default/classes \
	  --source-dir force-app/main/default/staticresources \
	  --source-dir force-app/main/default/objects \
	  --source-dir force-app/main/default/customMetadata \
	  --source-dir force-app/main/default/externalCredentials \
	  --source-dir force-app/main/default/namedCredentials \
	  --source-dir force-app/main/default/permissionsets
	@for try in 1 2 3; do \
	  sf project deploy start --target-org $(ORG) --wait 10 --source-dir force-app/main/default/cspTrustedSites >/dev/null 2>&1 \
	    && { echo "Trusted URLs for source links deployed"; break; }; \
	  [ $$try = 3 ] && echo "Trusted URLs not deployed; run make org-trusted-urls to see why (links may show as redacted)" || sleep 20; \
	done
	@sf org assign permset --name Jack_Advisor_Agent --target-org $(ORG) >/dev/null 2>&1 \
	  && echo "Jack_Advisor_Agent assigned to you" || echo "Jack_Advisor_Agent already assigned to you"

org-key:          ## store your Anthropic key on the External Credential (hidden input, never on disk)
	ORG=$(ORG) bash scripts/org_key.sh

org-agent-user:   ## give the agent user both permission sets and set default_agent_user (AGENT_USER=... optional)
	ORG=$(ORG) AGENT_USER=$(AGENT_USER) bash scripts/org_agent_user.sh

org-agent:        ## deploy Apex first, then validate and publish the agent (activate the new version in Builder)
	@grep -q UPDATE_WITH_YOUR_DEFAULT_AGENT_USER force-app/main/default/aiAuthoringBundles/Jack_Architecture_Advisor/Jack_Architecture_Advisor.agent && \
	  echo "Run make org-agent-user first (sets default_agent_user and the agent permission sets)." && exit 1 || true
	@git fetch -q origin 2>/dev/null; test "$$(git rev-parse HEAD)" = "$$(git rev-parse origin/main)" || \
	  echo "Note: this copy is behind origin/main. Run git pull first, or you may publish an old agent."
	$(MAKE) --no-print-directory org-deploy
	sf agent validate authoring-bundle --api-name Jack_Architecture_Advisor --target-org $(ORG)
	sf agent publish authoring-bundle --api-name Jack_Architecture_Advisor --target-org $(ORG)
	@echo "Published. In Builder, activate the newest version; its description ends with the Build marker."

org-trusted-urls: ## Trusted URLs for the primary-source domains, so Agentforce shows source links
	sf project deploy start --target-org $(ORG) --wait 10 --source-dir force-app/main/default/cspTrustedSites

org-trace:        ## 30-minute debug log for the agent user (then ask Jack in Builder Preview)
	ORG=$(ORG) AGENT_USER=$(AGENT_USER) bash scripts/org_trace.sh trace

org-logs:         ## JACK lines from the agent user's newest debug logs
	ORG=$(ORG) AGENT_USER=$(AGENT_USER) bash scripts/org_trace.sh logs

org-check:        ## one live Claude call from Apex through the Named Credential
	sf apex run --target-org $(ORG) --file scripts/org/check_claude.apex | grep -E "JACK|Error|error" || true

org-test:         ## Apex tests in the org
	sf apex run test --target-org $(ORG) --class-names JackAdvisorServiceTest --result-format human --wait 10
