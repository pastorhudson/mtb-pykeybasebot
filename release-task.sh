#!/bin/bash

if [[ -z "${MARVN_RELEASE_TOKEN:-}" ]]; then
    printf '%s\n' "MARVN_RELEASE_TOKEN is not set; skipping release notification."
    exit 0
fi

if ! payload="$(python3 -c 'import json, os; print(json.dumps({"message": "New Marvn Released", "token": os.environ["MARVN_RELEASE_TOKEN"]}))')"; then
    printf '%s\n' "Could not prepare release notification; continuing deployment." >&2
    exit 0
fi

response_code="$(printf '%s' "$payload" | curl --silent --fail --location --max-time 10 \
    --output /dev/null --write-out '%{http_code}' \
    --header "Content-Type: application/json" --data-binary @- \
    "https://marvn.app/add_message" 2>/dev/null)"
curl_status=$?

if [[ "$curl_status" -eq 0 ]]; then
    printf '%s\n' "Release notification sent."
else
    printf 'Release notification failed (curl exit %s, HTTP %s); continuing deployment.\n' \
        "$curl_status" "${response_code:-000}" >&2
fi
