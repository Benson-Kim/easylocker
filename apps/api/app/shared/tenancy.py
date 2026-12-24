from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy.orm import Mapped, ORMExecuteState
from sqlalchemy.sql import Delete, Select, Update

from app.shared.scope import Scope

SCOPED = "organisation_scope_applied"

Statement = TypeVar("Statement", Select[Any], Update, Delete)


class UnscopedAccess(Exception):
    """A programming error: a statement on organisation-owned records did not state its scope."""


class OrganisationOwned:
    """Rows that belong to one organisation. Every ORM statement on them must go through within."""

    organisation_id: Mapped[UUID]


def within(statement: Statement, table: type[OrganisationOwned], scope: Scope) -> Statement:
    if not scope.everything:
        statement = statement.where(table.organisation_id == scope.organisation_id)
    return statement.execution_options(**{SCOPED: True})


def refuse_unscoped(state: ORMExecuteState) -> None:
    if not (state.is_select or state.is_update or state.is_delete):
        return
    if state.execution_options.get(SCOPED) or state.is_column_load:
        return
    for mapper in state.all_mappers:
        if issubclass(mapper.class_, OrganisationOwned):
            raise UnscopedAccess(f"{mapper.class_.__name__} was read or changed without a scope")
