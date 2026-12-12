#!/usr/bin/env bash
# Store your Anthropic API key on the Anthropic_API External Credential, without writing it anywhere.
#
#   sf org login web --alias trustgate     # once, as the org admin
#   make org-deploy                        # creates the credential slots first
#   make org-key                           # asks for the key with hidden input
#
# The key goes over HTTPS to the Connect REST API (named-credentials/credential) on stdin.
# It never lands in a file, a shell history line, or a debug log.
set -euo pipefail
ORG="${ORG:-trustgate}"
API="v65.0"
EC="Anthropic_API"
PRINCIPAL="AnthropicKey"

command -v sf >/dev/null || { echo "sf CLI not found: npm install -g @salesforce/cli"; exit 1; }
INSTANCE="$(sf org display --target-org "$ORG" --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["instanceUrl"])')"
ACCESS="$(sf org auth show-access-token --target-org "$ORG" --json 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["accessToken"])' 2>/dev/null || \
          sf org display --target-org "$ORG" --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["accessToken"])')"

printf 'Paste your Anthropic API key (input hidden), then press Enter: '
IFS= read -rs KEY; echo
[ -n "$KEY" ] || { echo "No key entered."; exit 1; }

BODY="$(KEY="$KEY" python3 -c 'import json,os,sys; print(json.dumps({"externalCredential":sys.argv[1],"principalName":sys.argv[2],
  "principalType":"NamedPrincipal","authenticationProtocol":"Custom",
  "credentials":{"ApiKey":{"value":os.environ["KEY"],"encrypted":True}}}))' "$EC" "$PRINCIPAL")"
unset KEY
URL="$INSTANCE/services/data/$API/named-credentials/credential"
call() { printf '%s' "$BODY" | curl -s -o /dev/null -w '%{http_code}' -X "$1" "$2" \
  -H "Authorization: Bearer $ACCESS" -H 'Content-Type: application/json' --data-binary @-; }
CODE="$(call POST "$URL")"
[ "${CODE:0:1}" = "2" ] || CODE="$(call PUT "$URL?externalCredential=$EC&principalName=$PRINCIPAL&principalType=NamedPrincipal")"
unset BODY
if [ "${CODE:0:1}" = "2" ]; then
  echo "✓ ApiKey stored on $EC / $PRINCIPAL ($CODE). Next: make org-check"
else
  echo "✗ Storing the key failed ($CODE). Use Setup instead: Named Credentials > External Credentials > Anthropic API > Principals > AnthropicKey > Edit > add ApiKey."
  exit 1
fi
