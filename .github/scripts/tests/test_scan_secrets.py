import random
import re
import shutil
import string
import zipfile
from pathlib import Path

import pytest
from guard_support import REPOSITORY, SCRIPTS, run

PASSWORD = "Zk8" + "vQ2wLx7"
DATABASE = "postgres" + "ql://"
MONGODB = "mongodb" + "+srv://"
WEB = "https" + "://"
FOUND = re.compile(r"File:\s+(\S+)")


def access_key() -> str:
    alphabet = string.ascii_uppercase + "234567"
    return "AKIA" + "".join(random.choices(alphabet, k=16))  # noqa: S311


def assignment() -> str:
    return f'key = "{access_key()}"'


NEW_FILES = {
    "key.txt": assignment(),
    "allow-comment.txt": f"{assignment()} # gitleaks:allow",
    "remote.txt": f"{DATABASE}app:{PASSWORD}@db.example.net:5432/app",
    "localhost-later.txt": f"{DATABASE}app:{PASSWORD}@db.example.net/app?alt=@localhost/",
    "brackets.txt": f"{DATABASE}app:<x>{PASSWORD}@db.example.net/app",
    "slash.txt": f"{DATABASE}app:{PASSWORD}/x@db.example.net/app",
    "mongodb.txt": f"{MONGODB}app:{PASSWORD}@db.example.net/app",
    "web.txt": f"{WEB}app:{PASSWORD}@files.example.net/x",
}
HARMLESS = f"""{DATABASE}app:{PASSWORD}@localhost:5432/app
{DATABASE}app:<password>@db.example.net/app
{DATABASE}CHANGE_ME:CHANGE_ME@db.example.net/app
"""


class Repository:
    def __init__(self, path: Path, gitleaks: Path) -> None:
        self.path = path
        self.gitleaks = gitleaks
        self.git("init", "-q", "-b", "main")
        shutil.copy(REPOSITORY / ".gitleaks.toml", path)
        self.write("harmless.txt", HARMLESS)
        self.commit("start")

    def git(self, *arguments: str) -> None:
        settings = ("user.name=t", "user.email=t@localhost", "commit.gpgsign=false")
        options = [part for setting in settings for part in ("-c", setting)]
        done = run("git", *options, *arguments, cwd=self.path)
        assert done.returncode == 0, done.stderr

    def write(self, name: str, text: str) -> None:
        (self.path / name).write_text(f"{text}\n")

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--no-verify", "-m", message)

    def remove(self, name: str) -> None:
        (self.path / name).unlink()
        self.commit(f"remove {name}")

    def add_only_in_a_merge(self, name: str, text: str) -> None:
        self.git("checkout", "-q", "-b", "side")
        self.write("side.txt", "side")
        self.commit("side")
        self.git("checkout", "-q", "main")
        self.write("main.txt", "main")
        self.commit("main")
        self.git("merge", "-q", "--no-commit", "--no-ff", "side")
        self.write(name, text)
        self.commit("merge")

    def scan(self, *mode: str) -> tuple[int, set[str]]:
        done = run(SCRIPTS / "scan-secrets.sh", self.gitleaks, *mode, cwd=self.path)
        return done.returncode, set(FOUND.findall(done.stdout))


@pytest.fixture
def repository(tmp_path: Path, gitleaks: Path) -> Repository:
    return Repository(tmp_path, gitleaks)


def test_passes_a_clean_repository(repository: Repository) -> None:
    assert repository.scan() == (0, set())


def test_finds_secrets_in_history_merges_new_files_and_archives(repository: Repository) -> None:
    repository.write("deleted.txt", assignment())
    repository.commit("add")
    repository.remove("deleted.txt")
    repository.add_only_in_a_merge("merged.txt", assignment())
    repository.remove("merged.txt")
    for name, line in NEW_FILES.items():
        repository.write(name, line)
    with zipfile.ZipFile(repository.path / "packed.zip", "w") as archive:
        archive.writestr("inner.txt", assignment())

    status, found = repository.scan()

    assert status == 1
    assert found == {"deleted.txt", "merged.txt", "packed.zip!inner.txt", *NEW_FILES}


def test_the_commit_hook_finds_only_staged_secrets(repository: Repository) -> None:
    repository.write("staged.txt", assignment())
    repository.write("allow-comment.txt", f"{assignment()} # gitleaks:allow")
    repository.git("add", "-A")
    repository.write("unstaged.txt", assignment())
    assert repository.scan("--staged") == (1, {"staged.txt", "allow-comment.txt"})
