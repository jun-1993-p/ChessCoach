"""`uv run python -m tests`로 타입 검사와 테스트를 함께 돌려요."""

import subprocess
import sys

sys.exit(max(subprocess.call([sys.executable, "-m", name]) for name in ("mypy", "pytest")))
