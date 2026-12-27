"""PreToolUse hook: stop a git push when a test fails."""

import subprocess
import sys

result = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True)

if result.returncode != 0:
    print("Push blocked: the tests did not pass.", file=sys.stderr)
    print(result.stdout[-1500:], file=sys.stderr)
    sys.exit(2)
