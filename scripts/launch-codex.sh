#!/bin/bash

# The shared Codex home can point to a daemon from a different CLI release.
# Pass the flag through the existing entrypoint so older images work without
# a rebuild. Never replace the daemon underneath a running conversation.
launch_codex() {
    local container="$1"
    shift
    local args=()
    if docker exec "$container" codex --help 2>/dev/null | grep -Eq '^[[:space:]]+--no-daemon([[:space:]]|$)'; then
        args+=(--no-daemon)
    fi
    docker exec "$@" -it "$container" /entrypoint.sh codex "${args[@]}"
}
