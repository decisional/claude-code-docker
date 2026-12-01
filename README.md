# LLM CLI Docker Environment

A Docker container with Claude Code CLI, OpenAI Codex CLI, and Git pre-installed. Run either Claude Code or Codex in isolated containers with full GitHub integration.

## Prerequisites

- Docker and Docker Compose installed
- Git configured on your host machine
- Python 3 on the host (used to synchronize cached Linux CLI builds)
- **For Claude Code**: Claude Code installed on macOS (run `claude login` to authenticate)
- **For Codex CLI**: OpenAI API key (get from https://platform.openai.com/api-keys)

## Choosing Between Claude Code and Codex CLI

This environment supports both Claude Code and OpenAI Codex CLI. You can run instances of either, or both simultaneously:

- **Claude Code instances**: Use `./cc-start`, `./cc-exec`, `./cc-list`, etc.
- **Codex CLI instances**: Use `./codex-start`, `./codex-exec`, `./codex-list`, etc.

Both share the same Git configuration, SSH keys, and GitHub CLI setup, so all GitHub operations (clone, push, PR creation) work identically for both.

## Desktop App Preview

This repo now also includes a first-pass desktop shell in `desktop/README.md`.

It gives you:
- one window for all Claude and Codex sessions
- a left sidebar of sessions
- an embedded interactive terminal for each attached session
- stop, reset, and remove actions from the UI

Run it locally from this repo:

```bash
cd desktop
npm install
npm run dev
```

## Warp Tab Workflow

If you prefer using Warp directly, `autodex-warp` opens Autodex sessions as tabs in a single Warp launch configuration. This is the no-tmux flow: Warp owns the visible terminal tab and the session attaches through `docker exec`.

```bash
# Show existing Claude/Codex Docker sessions
./autodex-warp list

# Open all running Autodex Docker sessions as Warp tabs
./autodex-warp open

# Include stopped sessions too
./autodex-warp open --all

# Create/open a new Claude tab without tmux
./autodex-warp open claude my-task --branch feature/my-task --repo autodex

# Create/open a new Codex tab without tmux
./autodex-warp open codex reviewer --repo autodex
```

Use Warp's vertical tabs/sidebar to switch between sessions instead of arranging sessions as split panes.

If Warp opens the agent conversation/history sidebar instead of a real tab sidebar, enable Warp's vertical tab mode:

```bash
./autodex-warp vertical-tabs-settings
```

Add the printed settings to `~/.warp/settings.toml`, then restart/reload Warp and toggle the Tabs Panel with `Cmd+Shift+B`. The Tabs Panel is separate from Warp's agent conversation/history panel.

## Setup

### Option 1: Build Image with Credentials Baked In (Recommended)

This approach extracts credentials from your macOS Keychain and bakes them directly into the Docker image:

```bash
# 1. Login to Claude on your Mac (one-time)
claude login

# 2. Build the Docker image with credentials
./build.sh

# 3. Run containers - no authentication needed!
docker-compose run --rm claude-code
```

**How it works:**
- `build.sh` extracts your OAuth credentials from macOS Keychain
- Copies Git config, SSH keys, and GitHub CLI config to ./git-data/
- Auto-detects your user ID/group ID and sets it in .env for proper file permissions
- Credentials are copied into the Docker image during build
- Every container from this image is pre-authenticated
- Rebuild when credentials expire or you want to update

**For GitHub operations (push, PR creation):**
```bash
# Authenticate GitHub CLI on your host first (one-time)
gh auth login

# Then build - it will copy your gh config
./build.sh
```

### Option 2: Volume-Based Setup (Alternative)

If you prefer to manage credentials as mounted volumes:

```bash
# 1. Run setup script
./setup.sh

# This will:
# - Copy Git config from ~/.gitconfig to ./git-data/
# - Copy SSH keys from ~/.ssh/ to ./git-data/
# - Create .env file for git repository configuration

# 2. Authenticate on first run
docker-compose up -d
docker exec -it claude-code-env claude
# Login when prompted - credentials saved to ./claude-data/
```

### Configure Automatic Git Repository Cloning (Optional)

Edit `.env` to auto-clone a repository on container startup:

```bash
# .env
GIT_REPO_URL=git@github.com:username/repo.git
GIT_BRANCH=main  # Optional: specify branch
GIT_CLONE_DIR=my-project  # Optional: specify directory name
```

### Configure Claude Code Runtime Flags (Optional)

Edit `.env` to run Claude with the `--dangerously-skip-permissions` flag:

```bash
# .env
# Enable --dangerously-skip-permissions flag
CLAUDE_SKIP_PERMISSIONS=true
```

**Warning:** Use this flag with extreme caution:
- `--dangerously-skip-permissions`: Bypasses all permission checks (includes both auto-approve and sandboxing bypass)
- Recommended only for sandboxes with no internet access
- Use only in trusted Docker container environments where you want full automation

### Configure OpenAI Codex CLI (Optional)

To use Codex CLI instead of Claude Code, add your OpenAI API key to `.env`:

```bash
# .env
OPENAI_API_KEY=sk-your_openai_api_key_here
```

You can get an API key from https://platform.openai.com/api-keys

### Configure Codex Runtime Flags (Optional)

Edit `.env` to run Codex with approval bypass flags:

```bash
# .env
# Option 1: Full YOLO mode (bypasses ALL approvals and sandboxing)
CODEX_YOLO=true

# Option 2: Just disable approval prompts (keeps sandboxing)
CODEX_NO_APPROVAL=true
```

**Warning:** Use these flags with extreme caution:
- `CODEX_YOLO=true`: Enables `--yolo` flag - bypasses all approvals AND sandboxing
- `CODEX_NO_APPROVAL=true`: Enables `--ask-for-approval never` - only disables approval prompts
- Recommended only for hardened setups like Docker with no internet access
- Use only in trusted container environments where you want full automation

**Persistent configuration** is available in `codex-data/config.toml`:
```toml
# Disables approval prompts for all operations
approval_policy = "never"

# Full filesystem access without sandboxing
sandbox_mode = "danger-full-access"
```

## Usage

### Quick Start Scripts (Recommended)

#### Claude Code Instances

The easiest way to manage multiple Claude Code instances:

```bash
# Start a new instance (auto-creates from current directory name)
./cc-start

# Or specify a custom name
./cc-start my-project

# Resume/connect to an existing instance (preserves branch state)
./cc-exec my-project

# Reset instance to latest main (for starting a new task on same container)
./cc-reset my-project

# Open a zsh shell in an instance
./cc-shell my-project

# List all instances
./cc-list

# Stop an instance
./cc-stop my-project

# Remove an instance
./cc-rm my-project

# Remove all stopped instances
./cc-clean
```

#### Codex CLI Instances

Manage Codex CLI instances with the same commands, just use `codex-` prefix:

```bash
# Start a new Codex instance
./codex-start

# Or specify a custom name
./codex-start my-project

# Resume/connect to an existing instance (preserves branch state)
./codex-exec my-project

# Reset instance to latest main (for starting a new task on same container)
./codex-reset my-project

# Open a zsh shell in an instance
./codex-shell my-project

# List all Codex instances
./codex-list

# Stop an instance
./codex-stop my-project

# Remove an instance
./codex-rm my-project

# Remove all stopped Codex instances
./codex-clean
```

**How it works:**
- Each instance gets its own isolated container
- Instances stay alive in the background (won't die on Ctrl+C)
- `exec` preserves your branch state — reconnect and pick up where you left off
- `reset` checks out latest main — reuse a container for a new task without creating a new one
- You can run multiple instances simultaneously for different projects
- Claude Code and Codex CLI instances are separate - you can run both at the same time
- Instance names are used as docker-compose project names

### If you used build.sh (Credentials Baked In)

Containers are pre-authenticated - just run them:

```bash
# One-off container (recommended for quick tasks)
docker-compose run --rm claude-code

# Or persistent container
docker-compose up -d
docker-compose exec claude-code claude

# Stop when done
docker-compose down
```

**Benefits:**
- ✅ No authentication prompts
- ✅ Works with `--rm` (disposable containers)
- ✅ Credentials in the image itself
- ⚠️ Rebuild image when credentials expire

### If you used setup.sh (Volume-Based)

Use persistent containers to avoid re-authentication:

```bash
# Start a persistent container
docker-compose up -d

# Run Claude (authenticate on first run)
docker-compose exec claude-code claude

# Future runs in same container - no login needed
docker-compose exec claude-code claude

# Stop when done
docker-compose down
```

**Note:** If using `docker-compose run --rm`, you may be asked to authenticate each time since the container is destroyed after exit.

### Mounting a Host Directory (Screenshots, Files, etc.)

You can mount a directory from your host machine into the container at the **same path**, so file paths copied from Finder or macOS work directly inside the container:

```bash
# .env
HOST_MOUNT_DIR=/Users/yourname/Desktop
```

**How it works:**
- The directory is mounted read-only at the exact same path inside the container
- When you take a screenshot and it lands on your Desktop, the path you copy from Finder (e.g., `/Users/yourname/Desktop/Screenshot.png`) works as-is inside the container
- Claude Code can read the file at that path directly — no path translation needed

**Example workflow:**
1. Set `HOST_MOUNT_DIR=/Users/yourname/Desktop` in `.env`
2. Take a screenshot (saved to Desktop)
3. Start or recreate your container: `./cc-start my-instance`
4. Paste the file path into Claude Code — it just works

**Note:** The mount is set at container creation time. If you add or change `HOST_MOUNT_DIR` after a container is already created, you'll need to remove and recreate the container (`./cc-rm <name>` then `./cc-start <name>`).

### Sharing Data Across Instances

All instances have read-only access to a shared directory at `/shared` inside the container:

```bash
# On your host machine, copy data to the shared folder
cp -r /path/to/dataset ./shared/mydata

# Now all running instances can access it at /shared/mydata (read-only)
./cc-exec instance1
# Inside container: ls /shared/mydata

./cc-exec instance2
# Inside container: ls /shared/mydata
```

**Use cases:**
- Share datasets across multiple instances (read-only)
- Provide common configuration or reference data
- Share models, prompts, or test data
- Quick data staging without rebuilding containers

**Note:** The shared directory is mounted read-only (`:ro`) inside containers for safety. Containers cannot modify files in `/shared`. To update shared data, modify files in `./shared` on your host machine.

## Advanced Usage

### Using Docker directly (without docker-compose)

```bash
# Build image (uses build.sh approach)
./build.sh

# Run container
docker run -it --rm \
  -e GIT_REPO_URL=https://github.com/user/repo \
  claude-code-docker_claude-code

# Or with bash access
docker run -it --rm \
  claude-code-docker_claude-code /bin/bash
```

## Features

- Node.js 20
- Claude Code CLI (native Linux build matching the host CLI at session start)
- OpenAI Codex CLI (Linux build matching the host CLI at session start)
- Python 3 with pip, venv, Poetry, and common packages (psycopg2-binary, requests)
- Go 1.23.5
- Git
- GitHub CLI (v2.40.0)
- Automatic git repository cloning (optional, configured via .env)
- Configurable Claude runtime flag (`--dangerously-skip-permissions`)
- Support for OpenAI API key configuration
- Writable credentials directories (memories and settings persist)
- Writable Git configuration and SSH keys (git operations persist, can do git clone/push)
- Isolated workspace per container (enables multi-branch parallel work)
- Run multiple Claude Code and Codex CLI instances simultaneously

## Customization

### Configure Git inside container

Git config is stored in `./git-data/.gitconfig` and persists between container runs. You can edit it directly or from inside the container:

```bash
docker exec -it claude-code-env bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

Changes will be saved to `./git-data/.gitconfig` and persist across container restarts.

### Automatic Git Repository Cloning

The container automatically clones a git repository on startup if `GIT_REPO_URL` is set in `.env`:

```bash
# .env
GIT_REPO_URL=git@github.com:username/repo.git
GIT_BRANCH=main  # Optional: defaults to repo's default branch
GIT_CLONE_DIR=my-project  # Optional: defaults to repo name
```

**How it works:**
- On container startup, if `GIT_REPO_URL` is set, the entrypoint script clones the repo
- The repo is cloned into `/workspace/<directory-name>`
- If the directory already exists, cloning is skipped (preserves your local changes)
- Your working directory is automatically set to the cloned repo

**Example:**
```bash
# Set in .env
GIT_REPO_URL=git@github.com:myuser/myproject.git

# Run container
docker-compose run --rm claude-code

# Container automatically:
# 1. Clones myproject to /workspace/myproject
# 2. Changes to /workspace/myproject directory
# 3. Starts Claude Code in that directory
```

### Install additional tools

Modify the Dockerfile to add more dependencies:

```dockerfile
RUN apt-get update && apt-get install -y \
    git \
    curl \
    ca-certificates \
    vim \
    python3 \
    && rm -rf /var/lib/apt/lists/*
```

### Install npm packages at container startup

If you need additional JavaScript packages (like `pg` for PostgreSQL) available in every container:

**Option 1: Add to Dockerfile (baked into image)**
```dockerfile
# Add after the Claude Code/Codex installation section
RUN npm install -g pg
```

**Option 2: Add to entrypoint script (installed at startup)**

The entrypoint script (`entrypoint.sh`) automatically installs project dependencies in the background when a cloned repository has a `package.json`. It detects the package manager from lockfiles and `packageManager`, then uses `pnpm`, `yarn`, or `npm` as appropriate:

```bash
# Already included in entrypoint.sh
package_manager=$(detect_node_package_manager "$dir")
install_node_dependencies "$dir" "$package_manager"
```

To add additional tooling, prefer one of these:

```bash
# Add the package to the project's own manifest and lockfile, or
# bake a global tool into the image if every project should have it.
RUN npm install -g pg
```

**When to use each option:**
- **Option 1 (Dockerfile)**: Use when packages are needed by all projects and should be pre-installed
- **Option 2 (Entrypoint)**: Use the repo's own package manager to install its declared dependencies automatically at startup

## Notes

- Each container has an **isolated workspace** at `/workspace`
  - If `GIT_REPO_URL` is set, repositories are auto-cloned here on startup
  - Changes exist only within the container (enables multi-branch parallel work)
  - Different containers can work on different branches simultaneously
  - Use git push to persist your work to the remote repository
- The `claude-data` directory contains a writable copy of your Claude credentials
  - Memories and settings saved in the container will persist here
  - This is a local copy - your original `~/.claude` remains unchanged
  - Re-run `./setup.sh` if you need to refresh credentials from `~/.claude`
- The `git-data` directory contains writable Git config and SSH keys
  - Git operations (clone, push, pull) work seamlessly
  - SSH keys are copied with proper permissions (600/700)
  - Git credentials and config persist across container restarts
  - Your original `~/.gitconfig` and `~/.ssh` remain unchanged
  - Re-run `./build.sh` if you need to refresh from your host system
- Configure automatic git cloning in `.env` file
  - Leave `GIT_REPO_URL` empty to skip auto-cloning
  - Repository is only cloned once (won't overwrite existing directories)
- You must run `claude login` on your host machine before running setup
- **File permissions are automatically handled:**
  - `build.sh` detects your user ID and group ID
  - Container runs as your user, not root
  - Files created in mounted volumes have proper ownership
  - Works across different systems (macOS, Linux) without manual configuration

## Troubleshooting

### Keeping container CLIs aligned with the host

`cc-start` and `codex-start` read the version of the corresponding CLI on your
host. Since macOS executables cannot run in Linux containers, the launchers
prepare the matching Linux release in `cli-data/linux-cli-cache/`, keyed by CLI,
container architecture, and version. Update your host CLI normally; the next
session launch detects its new version and prepares that Linux release once.

A matching installation already in the target container can seed the cache.
Otherwise a disposable container downloads the exact version without mounting
your workspace or credentials. Downloads are locked across concurrent launches,
validated with `--version`, and published only after success. The first launch
for a version can take several minutes and prints that it is downloading.
Later containers copy the cached installation locally; reconnecting to a container
that already has that version skips the copy. No image rebuild is required.

Each container keeps versioned executables and switches a small launcher wrapper
atomically. Running sessions keep their existing process; reconnecting to a live
tmux session does not restart it. A fresh CLI process uses the selected version.
Claude's built-in updater is disabled in this wrapper so it stays aligned with
the host. The old `CLAUDE_AUTO_UPDATE`, `CODEX_AUTO_UPDATE`, and startup
`CLAUDE_CODE_VERSION` settings no longer control session CLI selection
(`CLAUDE_CODE_VERSION` can still select the build-time image version).

If the host CLI is unavailable, startup uses the existing container CLI. If a
new matching release cannot be downloaded, startup reports the mismatch and uses
a working installed CLI, retrying on the next launch. Complete cached releases
work offline. Old releases remain cached for reuse.

Run cache regression checks with `python3 scripts/test_cli_cache.py`.

### Error: "not a directory" when mounting .gitconfig

If you see an error like:
```
error mounting ".../git-data/.gitconfig" to rootfs at "/root/.gitconfig":
not a directory: Are you trying to mount a directory onto a file (or vice-versa)?
```

This happens when Docker created `.gitconfig` as a directory instead of a file. To fix:

```bash
# Quick fix - run the fix script
./fix-gitconfig.sh
```

Or manually:
```bash
# Remove the incorrect directory
rm -rf git-data/.gitconfig

# Run build.sh again (it now handles git config setup)
./build.sh
```

**Why this happens:** Earlier versions of `build.sh` didn't create the `git-data/.gitconfig` file. When `docker-compose` tried to mount the non-existent file, Docker created it as a directory instead, causing the error.

### Claude asks for login every time

This happens if the credentials aren't being persisted properly. To fix:

1. **Check your setup**:
   ```bash
   ./check-setup.sh
   ```

2. **Verify claude-data exists and has credentials**:
   ```bash
   ls -la ./claude-data/.credentials.json
   ```

3. **If the file exists but login is still required**:
   - Login once inside the container - the authentication will persist in `./claude-data`
   - On subsequent runs, you won't need to login again

4. **If credentials are missing**:
   ```bash
   # Re-run setup to copy credentials
   ./setup.sh
   ```

### Git clone fails with permission denied

**Problem:** Git operations fail with "Permission denied (publickey)" or similar errors.

**Solution:**

1. **Check SSH keys are copied:**
   ```bash
   ls -la ./git-data/.ssh/
   # Should show your keys (id_rsa, id_ed25519, etc.) with permissions 600
   ```

2. **If keys are missing, re-run build:**
   ```bash
   ./build.sh
   ```

3. **Check your host SSH keys exist:**
   ```bash
   ls -la ~/.ssh/
   # You should have id_rsa or id_ed25519 files
   ```

4. **If you don't have SSH keys, create them:**
   ```bash
   ssh-keygen -t ed25519 -C "your.email@example.com"
   # Add the public key to GitHub: https://github.com/settings/keys
   ```

5. **For GitHub CLI authentication:**
   ```bash
   # On your host machine
   gh auth login
   # Then rebuild
   ./build.sh
   ```

### Container can't find git repository

Make sure `.env` file has the correct repository URL:

```bash
cat .env | grep GIT_REPO_URL
```
