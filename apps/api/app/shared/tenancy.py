from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import ColumnElement, Table, event, inspect
from sqlalchemy.orm import Mapped, Mapper, ORMExecuteState
from sqlalchemy.sql import Delete, Select, Update
from sqlalchemy.sql.elements import ColumnClause
from sqlalchemy.sql.selectable import AliasedReturnsRows, Lateral

from app.shared.scope import Scope

SCOPED = "scoped_tables"
GUARDED = "needs_scope"

Reach = Scope | ColumnElement[bool]
Statement = TypeVar("Statement", Select[Any], Update, Delete)


class UnscopedAccess(Exception):
    """A programming error: a statement on guarded records did not state its scope."""


class Guarded:
    """Rows that not everyone may reach. Every statement must name each guarded table it reads,
    and each alias of one, in within. Statements written as text cannot be checked: do not use
    them."""


class OrganisationOwned(Guarded):
    """Guarded rows whose owner is in organisation_id, so a Scope alone decides who reaches them."""

    organisation_id: Mapped[UUID]


def within(statement: Statement, entity: Any, reach: Reach) -> Statement:
    """Limits a guarded class, or an alias of one, to what the actor may reach.

    A Scope is enough for OrganisationOwned rows. For others, such as rows two organisations may
    see, the feature builds the condition from the Scope its policy returns.
    """
    mapped = inspect(entity)
    if not isinstance(reach, Scope):
        statement = statement.where(reach)
    elif not reach.everything:
        if not issubclass(mapped.mapper.class_, OrganisationOwned):
            raise TypeError(f"{mapped.mapper.class_.__name__} needs a condition of its own")
        statement = statement.where(entity.organisation_id == reach.organisation_id)
    scoped = statement.get_execution_options().get(SCOPED, frozenset())
    return statement.execution_options(**{SCOPED: scoped | {mapped.selectable}})


def refuse_unscoped(state: ORMExecuteState) -> None:
    if not state.is_column_load:
        _check(state.statement, frozenset())


def _check(node: Any, scoped: frozenset[Any]) -> None:
    """Conditions may refer to rows scoped around them, so they inherit those scopes. A derived
    table reads its rows on its own, so it must state its own."""
    options = getattr(node, "get_execution_options", None)
    if options is not None:
        scoped |= options().get(SCOPED, frozenset())
    source = node.table if isinstance(node, ColumnClause) else node
    table = source.element if isinstance(source, AliasedReturnsRows) else source
    if isinstance(table, Table):
        if table.info.get(GUARDED) and source not in scoped:
            raise UnscopedAccess(f"{table.name} was read or changed without a scope")
        return
    if isinstance(node, ColumnClause):
        return
    if isinstance(node, AliasedReturnsRows) and not isinstance(node, Lateral):
        scoped = frozenset()
    for child in node.get_children():
        _check(child, scoped)


@event.listens_for(Mapper, "after_mapper_constructed")
def _mark_guarded(mapper: Mapper[Any], class_: type[Any]) -> None:
    if issubclass(class_, Guarded) and isinstance(mapper.local_table, Table):
        mapper.local_table.info[GUARDED] = True
