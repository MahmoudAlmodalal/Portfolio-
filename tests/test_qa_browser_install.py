"""Drive the installer with harmless stand-ins; never touch APT in these tests."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BrowserInstaller(unittest.TestCase):
    def simulate(self, group, failures=0, download_exit=0, hosted=False):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            python = tmp / "python"
            python.write_text("""#!/bin/bash
printf '%s\n' "$*" >> "$INSTALL_LOG"
if [[ "$3" == "install-deps" ]]; then
  attempts=$(grep -c 'install-deps' "$INSTALL_LOG")
  if (( attempts <= FAILURES )); then exit 23; fi
fi
if [[ "$3" == "install" ]]; then exit "$DOWNLOAD_EXIT"; fi
""")
            sleep = tmp / "sleep"
            sleep.write_text('#!/bin/sh\nprintf "wait %s\\n" "$1" >> "$INSTALL_LOG"\n')
            sudo = tmp / "sudo"
            sudo.write_text("""#!/bin/bash
set -e
[[ "$1" == env && "$2" == APT_CONFIG=* ]]
config="${2#APT_CONFIG=}"
grep -Fx 'Dir::Etc::sourcelist "/dev/null";' "$config" >&2
sources="$(dirname "$config")/sources.list.d/ubuntu.sources"
[[ $(grep -c '^Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg$' "$sources") == 2 ]]
grep -Fx 'URIs: https://archive.ubuntu.com/ubuntu/' "$sources" >&2
grep -Fx 'URIs: https://security.ubuntu.com/ubuntu/' "$sources" >&2
! grep -iE 'trusted|allow-insecure|microsoft' "$sources" "$config"
printf 'hosted APT options checked\n' >> "$INSTALL_LOG"
shift
exec env "$@"
""")
            for stub in (python, sleep, sudo):
                stub.chmod(0o755)
            log = tmp / "install.log"
            env = dict(os.environ, PATH=f"{tmp}:{os.environ['PATH']}", INSTALL_LOG=str(log),
                       FAILURES=str(failures), DOWNLOAD_EXIT=str(download_exit))
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/install_qa_browsers.sh"), group]
                + (["--hosted-ubuntu"] if hosted else []),
                capture_output=True, text=True, env=env, timeout=4,
            )
            return result, log.read_text().splitlines() if log.exists() else []

    def test_normal_runner_installs_only_the_requested_browsers(self):
        result, calls = self.simulate("renders")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ["-m playwright install-deps chromium", "-m playwright install chromium"])

    def test_transient_dependency_failure_retries_once_then_downloads(self):
        result, calls = self.simulate("interactions", failures=1)
        expected = "-m playwright install-deps chromium firefox webkit"
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, [expected, "wait 10", expected, "-m playwright install chromium firefox webkit"])
        self.assertIn("Retrying once", result.stdout)

    def test_persistent_dependency_failure_is_not_hidden(self):
        result, calls = self.simulate("focused", failures=2)
        self.assertEqual(result.returncode, 23)
        self.assertEqual(calls.count("-m playwright install-deps chromium firefox webkit"), 2)
        self.assertNotIn("-m playwright install chromium firefox webkit", calls)

    def test_hosted_runner_uses_signed_ubuntu_only_and_retries_without_weakening_it(self):
        result, calls = self.simulate("focused-journeys", failures=1, hosted=True)
        expected = "-m playwright install-deps chromium firefox webkit"
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ["hosted APT options checked", expected, "wait 10",
                                 "hosted APT options checked", expected, "-m playwright install chromium firefox webkit"])

    def test_both_journey_groups_run_all_three_engines(self):
        expected = ["-m playwright install-deps chromium firefox webkit",
                    "-m playwright install chromium firefox webkit"]
        for group in ("focused-journeys", "focused-journeys-b"):
            with self.subTest(group=group):
                result, calls = self.simulate(group)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, expected)

    def test_browser_download_failure_is_not_hidden(self):
        result, calls = self.simulate("renders", download_exit=17)
        self.assertEqual(result.returncode, 17)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
