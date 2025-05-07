#!/bin/bash

# Check if a filename is passed
if [ -z "$1" ]; then
  echo "Usage: $0 <json-file>"
  exit 1
fi

JSON_FILE="$1"

# Check if the file ends with .json
if [[ "$JSON_FILE" != *.json ]]; then
  exit 0
fi

# Check if the file exists
if [ ! -f "$JSON_FILE" ]; then
  exit 1
fi

# Use a temporary file to avoid issues with in-place editing
TMP_FILE=$(mktemp)

# Pretty-print using jq
if jq . "$JSON_FILE" > "$TMP_FILE"; then
  mv "$TMP_FILE" "$JSON_FILE"
else
  echo "Failed to parse JSON file: $JSON_FILE"
  exit 1
fi

