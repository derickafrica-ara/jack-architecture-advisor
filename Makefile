.PHONY: setup run run-offline test check playbook org-deploy org-key org-agent org-check org-test

PY ?= python3
ORG ?= trustgate
VENV := .venv
BIN := $(VENV)/bin
MODE ?= org
PORT ?= 8010

setup:            ## virtualenv + dependencies
	$(PY) -m venv $(VENV) && $(BIN)/pip install -q -r requirements-dev.txt

run: setup        ## chat page at http://localhost:8010 (MODE=org|apex|direct|offline)
	JACK_MODE=$(MODE) $(BIN)/uvicorn server.app:app --port $(PORT)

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
	sf org assign permset --name Jack_Advisor_Agent --target-org $(ORG) || true

org-key:          ## store your Anthropic key on the External Credential (hidden input, never on disk)
	ORG=$(ORG) bash scripts/org_key.sh

org-agent:        ## validate the agent, then deploy it as metadata (publish + activate in Agentforce Builder)
	@grep -q UPDATE_WITH_YOUR_DEFAULT_AGENT_USER force-app/main/default/aiAuthoringBundles/Jack_Architecture_Advisor/Jack_Architecture_Advisor.agent && \
	  echo "Set default_agent_user in the .agent file first (the Einstein Agent user's username)." && exit 1 || true
	sf agent validate authoring-bundle --api-name Jack_Architecture_Advisor --target-org $(ORG)
	sf agent publish authoring-bundle --api-name Jack_Architecture_Advisor --target-org $(ORG) || \
	  sf project deploy start --target-org $(ORG) --wait 20 --source-dir force-app/main/default/aiAuthoringBundles

org-check:        ## one live Claude call from Apex through the Named Credential
	sf apex run --target-org $(ORG) --file scripts/org/check_claude.apex | grep -E "JACK|Error|error" || true

org-test:         ## Apex tests in the org
	sf apex run test --target-org $(ORG) --class-names JackAdvisorServiceTest --result-format human --wait 10
