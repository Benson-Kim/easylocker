import shutil
import subprocess
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
REPOSITORY = SCRIPTS.parents[1]
TOOLS = REPOSITORY / ".make" / "bin"


def run(
    program: str | Path,
    *arguments: str | Path,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    stdin: str | None = None,
) -> "subprocess.CompletedProcess[str]":
    path = shutil.which(str(program))
    assert path, f"{program} is not installed"
    return subprocess.run(  # noqa: S603
        [path, *map(str, arguments)],
        cwd=cwd,
        env=env,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
