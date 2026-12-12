"""Test Codex launchers with a fake Docker CLI and no host credentials."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTAINER = "codex-test-claude-code-1"


class CodexStartupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        for name in ("codex-start", "codex-exec", "codex-reset"):
            shutil.copy(ROOT / name, self.work)
        scripts = self.work / "scripts"
        scripts.mkdir()
        shutil.copy(ROOT / "scripts/launch-codex.sh", scripts)
        for runtime in ("claude", "codex"):
            (scripts / f"{runtime}-auth-sync.sh").write_text(f"sync_{runtime}_credentials() {{ :; }}\n")
        (scripts / "sync-cli-cache.py").write_text("print('sync CLI')\n")
        docker = self.work / "docker"
        docker.write_text("""#!/bin/bash
echo "$*" >> "$HOME/calls"
case "$*" in
    *"tmux has-session"*) test "$STATE" = live ;;
    "ps -q "*) test "$STATE" = running && echo id ;;
    "ps -aq "*) test "$STATE" = stopped && echo id ;;
    "logs -f "*) echo "No git repository configured" ;;
    *"codex --help")
        case "$SUPPORT" in
            yes) echo '      --no-daemon' ;;
            no) echo '      --other' ;;
            error) exit 1 ;;
        esac ;;
    *"codex --version") echo "codex-cli 0.177.3" ;;
esac
""")
        docker.chmod(0o700)
        (self.work / "docker-compose").symlink_to(docker)

    def launch(self, name, *args, state="running", support="yes"):
        calls = self.work / "calls"
        calls.write_text("")
        result = subprocess.run(
            [str(self.work / name), "test", *args], cwd=self.work,
            env={"HOME": str(self.work), "PATH": str(self.work) + os.pathsep + os.environ["PATH"],
                 "AUTODEX_DESKTOP_INPUT_READY_MARKER": "1", "STATE": state, "SUPPORT": support},
            input="n", text=True, capture_output=True, timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return calls.read_text().splitlines(), result.stdout

    def test_live_reattach_does_not_touch_the_installation_or_config(self):
        (self.work / ".codex").mkdir()
        (self.work / ".codex/config.toml").write_text('model = "new"\n')
        calls, output = self.launch("codex-start", "--tmux", state="live")
        self.assertEqual(calls, [
            f"exec {CONTAINER} tmux has-session -t llm-session",
            f"exec -it {CONTAINER} tmux -u attach-session -d -t llm-session",
        ])
        self.assertEqual(output.count("AutodexInputReady"), 1)
        self.assertNotIn("sync CLI", output)

    def test_fresh_launch_uses_container_cli(self):
        for state in ("new", "stopped", "running"):
            with self.subTest(state=state):
                calls, _ = self.launch("codex-start", "--tmux", state=state)
                self.assertIn("USE_TMUX=true", calls[-1])
                self.assertTrue(calls[-1].endswith(f"{CONTAINER} /entrypoint.sh codex --no-daemon"))
                self.assertEqual(f"start {CONTAINER}" in calls, state == "stopped")

    def test_unsupported_flag_or_failed_probe_keeps_original_arguments(self):
        for support in ("no", "error"):
            with self.subTest(support=support):
                calls, _ = self.launch("codex-start", support=support)
                self.assertTrue(calls[-1].endswith("/entrypoint.sh codex"))

    def test_exec_is_separate_and_reset_remains_explicit(self):
        calls, _ = self.launch("codex-exec")
        self.assertIn("RESET_TO_MAIN=false", calls[-1])
        self.assertIn("USE_TMUX=false", calls[-1])
        self.assertTrue(calls[-1].endswith("/entrypoint.sh codex --no-daemon"))
        calls, _ = self.launch("codex-reset", "--tmux")
        self.assertIn("RESET_TO_MAIN=true", calls[-1])
        self.assertIn("USE_TMUX=true", calls[-1])
        self.assertTrue(calls[-1].endswith("/entrypoint.sh codex --no-daemon"))


if __name__ == "__main__":
    unittest.main()
