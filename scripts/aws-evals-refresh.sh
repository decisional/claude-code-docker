#!/bin/bash
# Export short-lived credentials for the host's `aws login` profile and hand them to claude-code-docker containers.
# Containers read them through boto3's credential_process: no AWS CLI and no refresh token inside a container.
#   - New containers mount ../aws-runtime at /run/aws-evals (docker-compose.yml).
#   - Claude containers created before that mount existed get the files copied in. Codex ones are left alone.
# Run every minute by launchd (scripts/aws-evals-install.sh). Sign in with: aws login --profile adit-evals
set -uo pipefail
umask 077

PROFILE="${AWS_EVALS_PROFILE:-adit-evals}"
DIR="$(cd "$(dirname "$0")/.." && pwd)/aws-runtime"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
# Homebrew's Python 3.15 needs Homebrew's expat, or the AWS CLI crashes on import.
[ -d /opt/homebrew/opt/expat/lib ] && export DYLD_LIBRARY_PATH=/opt/homebrew/opt/expat/lib

mkdir -p "$DIR"
printf '[default]\nregion = us-east-1\ncredential_process = /bin/cat /run/aws-evals/credentials.json\n' > "$DIR/config.tmp"
mv -f "$DIR/config.tmp" "$DIR/config"

ok=true
if aws configure export-credentials --profile "$PROFILE" --format process > "$DIR/credentials.tmp" \
    && grep -q '"SessionToken"' "$DIR/credentials.tmp"; then
    mv -f "$DIR/credentials.tmp" "$DIR/credentials.json"
else
    # Never leave stale or long-term keys behind.
    ok=false
    rm -f "$DIR/credentials.tmp" "$DIR/credentials.json"
    echo "$(date -u +%FT%TZ) export failed; run: aws login --profile $PROFILE" >&2
fi

for c in $(docker ps --filter 'name=^claude-.*-claude-code-1$' --format '{{.Names}}' 2>/dev/null); do
    mounts=$(docker inspect "$c" --format '{{range .Mounts}}{{println .Destination}}{{end}}') || continue
    grep -qx /run/aws-evals <<<"$mounts" && continue
    docker exec -u root "$c" sh -c 'mkdir -p /run/aws-evals && chown node /run/aws-evals && chmod 700 /run/aws-evals' || continue
    if $ok; then
        for f in config credentials.json; do
            docker exec -i "$c" sh -c 'umask 077; cat > "/run/aws-evals/$1.tmp" && mv -f "/run/aws-evals/$1.tmp" "/run/aws-evals/$1"' sh "$f" < "$DIR/$f"
        done
        # These containers have no AWS_CONFIG_FILE, so point boto3's default path at the same file. Keep any existing one.
        docker exec "$c" sh -c 'mkdir -p "$HOME/.aws"; [ -e "$HOME/.aws/config" ] || ln -s /run/aws-evals/config "$HOME/.aws/config"'
    else
        docker exec "$c" rm -f /run/aws-evals/credentials.json
    fi
done
$ok
