#!/usr/bin/env bash
set -euo pipefail

# Load OpenFOAM environment if the base image did not already load it.
if ! command -v simpleFoam >/dev/null 2>&1; then
  bashrc=""
  for candidate in \
    /usr/lib/openfoam/openfoam2512/etc/bashrc \
    /opt/OpenFOAM/OpenFOAM-v2512/etc/bashrc; do
    if [[ -f "$candidate" ]]; then bashrc="$candidate"; break; fi
  done
  if [[ -z "$bashrc" ]]; then
    bashrc="$(find /usr/lib/openfoam /opt/OpenFOAM -path '*/etc/bashrc' -type f -print -quit 2>/dev/null || true)"
  fi
  if [[ -z "$bashrc" ]]; then
    echo "ERROR: OpenFOAM bashrc not found in base image" >&2
    exit 127
  fi
  # Source in this shell so OpenFOAM variables are inherited by the task command.
  # shellcheck disable=SC1090
  source "$bashrc"
fi

exec "$@"
