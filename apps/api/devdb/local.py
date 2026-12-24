import json
import os
import secrets
import sys

from app.shared.settings import REPOSITORY_ROOT
from devdb.cluster import APP, OWNER, Cluster, Passwords

LOCAL = REPOSITORY_ROOT / ".local"
DATABASE = "easylocker"
DEFAULT_PORT = 54390


def write_private(name: str, content: str) -> None:
    path = LOCAL / name
    path.touch(mode=0o600)
    path.write_text(content)


def saved_passwords() -> Passwords:
    path = LOCAL / "postgres-passwords"
    if not path.exists():
        generated = {role: secrets.token_urlsafe(24) for role in ("admin", "owner", "app")}
        write_private(path.name, json.dumps(generated))
    return Passwords(**json.loads(path.read_text()))


def saved_key(name: str) -> str:
    path = LOCAL / name
    if not path.exists():
        write_private(path.name, secrets.token_urlsafe(32))
    return path.read_text()


def local_cluster() -> Cluster:
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    (LOCAL / ".gitignore").write_text("*\n")
    port = int(os.environ.get("DB_PORT", DEFAULT_PORT))
    return Cluster(data_dir=LOCAL / "postgres", port=port, passwords=saved_passwords())


def start() -> None:
    cluster = local_cluster()
    if not cluster.exists:
        cluster.initialise()
    if not cluster.running:
        cluster.start()
    if cluster.has_database(DATABASE):
        cluster.provision(DATABASE)
    else:
        cluster.create_database(DATABASE)
    write_private(
        "db.env",
        "ENVIRONMENT=local\n"
        f"DATABASE_URL={cluster.url(APP, DATABASE)}\n"
        f"MIGRATION_DATABASE_URL={cluster.url(OWNER, DATABASE)}\n"
        f"REQUEST_HASH_KEYS=1:{saved_key('request-hash-key')}\n"
        f"LOGIN_CODE_KEYS=1:{saved_key('login-code-key')}\n"
        f"GRANT_CODE_KEYS=1:{saved_key('grant-code-key')}\n"
        f"TAX_ID_KEYS=1:{saved_key('tax-id-key')}\n"
        f"TAX_ID_INDEX_KEY=1:{saved_key('tax-id-index-key')}\n"
        f"DEVICE_VERIFIER_KEYS=1:{saved_key('device-verifier-key')}\n"
        f"PLATFORM_SIGNING_KEY=1:{saved_key('platform-signing-key')}\n",
    )
    print(f"postgres on 127.0.0.1:{cluster.port}; connection settings in .local/db.env")


def stop() -> None:
    cluster = local_cluster()
    if cluster.exists and cluster.running:
        cluster.stop()
    (LOCAL / "db.env").unlink(missing_ok=True)
    print("stopped; data kept in .local/postgres")


if __name__ == "__main__":
    {"start": start, "stop": stop}[sys.argv[1]]()
