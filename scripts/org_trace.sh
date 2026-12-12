#!/usr/bin/env bash
# Debug Jack as the agent user.
#   make org-trace   turn on a 30-minute debug log for the agent user, then ask Jack in Builder Preview
#   make org-logs    show the JACK lines from the agent user's newest logs
set -euo pipefail
ORG="${ORG:-trustgate}"
q() { sf data query --target-org "$ORG" --json "$@"; }
first() { python3 -c "import json,sys; r=json.load(sys.stdin)['result']['records']; print(r[0]['$1'] if r else '')"; }

USER_NAME="${AGENT_USER:-$(q --query "SELECT Username FROM User WHERE Profile.Name = 'Einstein Agent User' AND IsActive = true ORDER BY CreatedDate DESC LIMIT 1" | first Username)}"
USER_ID="$(q --query "SELECT Id FROM User WHERE Username = '$USER_NAME'" | first Id)"
[ -n "$USER_ID" ] || { echo "Agent user not found; pass AGENT_USER=..." >&2; exit 1; }

case "${1:-trace}" in
  trace)
    LEVEL="$(q --use-tooling-api --query "SELECT Id FROM DebugLevel WHERE DeveloperName = 'JackDebug'" | first Id)"
    if [ -z "$LEVEL" ]; then
      LEVEL="$(sf data create record --use-tooling-api --target-org "$ORG" --json --sobject DebugLevel \
        --values "DeveloperName=JackDebug MasterLabel=JackDebug ApexCode=DEBUG Callout=INFO System=INFO Database=WARN Workflow=WARN Validation=WARN Visualforce=WARN ApexProfiling=WARN" \
        | python3 -c "import json,sys; print(json.load(sys.stdin)['result']['id'])")"
    fi
    START="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    END="$(python3 -c "import datetime as d; print((d.datetime.now(d.timezone.utc)+d.timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M:%SZ'))")"
    sf data create record --use-tooling-api --target-org "$ORG" --sobject TraceFlag \
      --values "TracedEntityId=$USER_ID DebugLevelId=$LEVEL LogType=USER_DEBUG StartDate=$START ExpirationDate=$END" >/dev/null
    echo "Debug log on for $USER_NAME for 30 minutes. Ask Jack in Builder Preview, then run: make org-logs"
    ;;
  logs)
    ids="$(q --query "SELECT Id FROM ApexLog WHERE LogUserId = '$USER_ID' ORDER BY StartTime DESC LIMIT 5" \
      | python3 -c "import json,sys; print(' '.join(r['Id'] for r in json.load(sys.stdin)['result']['records']))")"
    [ -n "$ids" ] || { echo "No logs yet for $USER_NAME. Run make org-trace, ask Jack in Preview, then retry."; exit 0; }
    for id in $ids; do
      sf apex get log --target-org "$ORG" --log-id "$id" | grep -E "JACK|CALLOUT_RESPONSE|EXCEPTION_THROWN|FATAL_ERROR|NAMED_CREDENTIAL" | head -20 || true
    done
    ;;
esac
