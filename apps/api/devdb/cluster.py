import os
import subprocess
from collections.abc import Collection
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import psycopg
from psycopg import sql
from typing_extensions import LiteralString

POSTGRES_BIN = Path(os.environ.get("POSTGRES_BIN", "/usr/lib/postgresql/19/bin"))
ROLES_SQL = Path(__file__).resolve().parents[1] / "provision" / "roles.sql"
ADMIN = "cluster_admin"
OWNER = "easylocker_owner"
APP = "easylocker_app"
SYSTEM_CLUSTER_PORTS = frozenset({5432, 5433, 5434})


MAX_SOCKET_PATH = 107


def run_tool(name: str, *arguments: str, env: dict[str, str] | None = None) -> None:
    if not (POSTGRES_BIN / name).is_file():
        raise RuntimeError(
            f"{POSTGRES_BIN / name} is missing. Install PostgreSQL 19, or set POSTGRES_BIN."
        )
    clean = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    result = subprocess.run(  # noqa: S603
        [str(POSTGRES_BIN / name), *arguments],
        env={**clean, **(env or {})},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=180,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{name} failed: {result.stderr.strip()}")


@dataclass(frozen=True)
class Passwords:
    admin: str = field(repr=False)
    owner: str = field(repr=False)
    app: str = field(repr=False)

    def of(self, role: str) -> str:
        return {ADMIN: self.admin, OWNER: self.owner, APP: self.app}[role]


@dataclass(frozen=True)
class Cluster:
    """A private Postgres cluster, on a unix socket when socket_dir is set, else on loopback TCP."""

    data_dir: Path
    port: int
    passwords: Passwords
    socket_dir: Path | None = None
    durable: bool = True

    def __post_init__(self) -> None:
        if self.port in SYSTEM_CLUSTER_PORTS:
            raise ValueError(f"port {self.port} belongs to a system cluster")
        if self.socket_dir and len(f"{self.socket_dir}/.s.PGSQL.{self.port}") > MAX_SOCKET_PATH:
            raise ValueError(f"{self.socket_dir} is too long for a unix socket; shorten TMPDIR")

    @property
    def host(self) -> str:
        return str(self.socket_dir) if self.socket_dir else "127.0.0.1"

    @property
    def exists(self) -> bool:
        return (self.data_dir / "PG_VERSION").exists()

    @property
    def running(self) -> bool:
        try:
            run_tool("pg_ctl", "-D", str(self.data_dir), "status")
        except RuntimeError:
            return False
        return True

    def initialise(self) -> None:
        password_file = self.data_dir.parent / f"{self.data_dir.name}.password"
        password_file.touch(mode=0o600)
        password_file.write_text(self.passwords.admin)
        try:
            run_tool(
                "initdb",
                *("-D", str(self.data_dir), "-U", ADMIN, "--pwfile", str(password_file)),
                *("--auth=scram-sha-256", "--encoding=UTF8", "--locale=C.UTF-8"),
                *([] if self.durable else ["--no-sync"]),
            )
        finally:
            password_file.unlink()

    def start(self) -> None:
        settings = {
            "port": str(self.port),
            "listen_addresses": "" if self.socket_dir else "127.0.0.1",
            "unix_socket_directories": str(self.socket_dir or ""),
            "timezone": "UTC",
        }
        if not self.durable:
            settings |= {"fsync": "off", "synchronous_commit": "off", "full_page_writes": "off"}
        options = " ".join(f"-c {key}='{value}'" for key, value in settings.items())
        log = self.data_dir / "server.log"
        run_tool("pg_ctl", "-D", str(self.data_dir), "-l", str(log), "-w", "-o", options, "start")

    def stop(self) -> None:
        run_tool("pg_ctl", "-D", str(self.data_dir), "-m", "fast", "-w", "stop")

    def connect_admin(self, database: str = "postgres") -> psycopg.Connection:
        return psycopg.connect(
            host=self.host,
            port=self.port,
            user=ADMIN,
            password=self.passwords.admin,
            dbname=database,
            autocommit=True,
            connect_timeout=30,
        )

    def url(self, role: str, database: str) -> str:
        netloc = f"{role}:{self.passwords.of(role)}@127.0.0.1:{self.port}"
        query = f"?{urlencode({'host': self.host})}" if self.socket_dir else ""
        return f"postgresql+psycopg://{netloc}/{database}{query}"

    def create_database(self, name: str, template: str = "template0") -> None:
        with self.connect_admin() as connection:
            connection.execute(
                sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                    sql.Identifier(name), sql.Identifier(template)
                )
            )
        self.provision(name)

    def has_database(self, name: str) -> bool:
        with self.connect_admin() as connection:
            row = connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
            return row.fetchone() is not None

    def drop_database(self, name: str) -> None:
        with self.connect_admin() as connection:
            connection.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
            )

    def empty_tables(self, name: str, *, keep: Collection[str] = ()) -> None:
        with self.connect_admin(name) as connection:
            tables = connection.execute(
                "SELECT tablename FROM pg_tables"
                " WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            ).fetchall()
            guards = connection.execute(
                "SELECT t.tgrelid::regclass::text, t.tgname FROM pg_trigger t"
                " JOIN pg_proc p ON p.oid = t.tgfoid WHERE p.proname = 'refuse_mutation'"
            ).fetchall()
            names = sql.SQL(", ").join(
                sql.Identifier(row[0]) for row in tables if row[0] not in keep
            )
            with connection.transaction():
                self._switch_guards(connection, guards, "DISABLE")
                connection.execute(sql.SQL("TRUNCATE {}").format(names))
                self._switch_guards(connection, guards, "ENABLE ALWAYS")

    @staticmethod
    def _switch_guards(
        connection: psycopg.Connection, guards: list[Any], mode: LiteralString
    ) -> None:
        for table, trigger in guards:
            connection.execute(
                sql.SQL("ALTER TABLE {} {} TRIGGER {}").format(
                    sql.Identifier(table), sql.SQL(mode), sql.Identifier(trigger)
                )
            )

    def provision(self, database: str) -> None:
        run_tool(
            "psql",
            *("-X", "-q", "-v", "ON_ERROR_STOP=1", "-f", str(ROLES_SQL)),
            *("-h", self.host, "-p", str(self.port), "-U", ADMIN, "-d", database),
            env={
                "PGPASSWORD": self.passwords.admin,
                "OWNER_PASSWORD": self.passwords.owner,
                "APP_PASSWORD": self.passwords.app,
            },
        )
