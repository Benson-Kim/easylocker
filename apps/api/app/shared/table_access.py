from alembic import op

APP_ROLE = "easylocker_app"


def allow_read(table: str) -> None:
    op.execute(f"GRANT SELECT ON {table} TO {APP_ROLE}")


def allow_insert_update(table: str) -> None:
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON {table} TO {APP_ROLE}")


def allow_insert_delete(table: str) -> None:
    op.execute(f"GRANT SELECT, INSERT, DELETE ON {table} TO {APP_ROLE}")


def allow_delete(table: str) -> None:
    op.execute(f"GRANT DELETE ON {table} TO {APP_ROLE}")


def make_append_only(table: str) -> None:
    op.execute(f"GRANT SELECT, INSERT ON {table} TO {APP_ROLE}")
    op.execute(
        f"CREATE TRIGGER {table}_refuse_mutation BEFORE UPDATE OR DELETE OR TRUNCATE ON {table} "
        "FOR EACH STATEMENT EXECUTE FUNCTION refuse_mutation()"
    )
    op.execute(f"ALTER TABLE {table} ENABLE ALWAYS TRIGGER {table}_refuse_mutation")
