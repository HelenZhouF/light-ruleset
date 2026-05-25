from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import UnaryExpression

from .models import Rule, RuleSet
from .schemas import RuleCreate, RuleUpdate, RuleSetCreate, RuleSetUpdate


_RULE_SORT_MAP: dict[str, str] = {
    "id": "id",
    "name": "name",
    "description": "description",
    "conditional": "conditional",
    "ruleFiredTrackingEnabled": "rule_fired_tracking_enabled",
    "status": "status",
    "commonRuleSetId": "common_rule_set_id",
    "commonRuleSetVersionId": "common_rule_set_version_id",
    "modifiedTimeStamp": "modified_time_stamp",
    "creationTimeStamp": "creation_time_stamp",
    "modifiedBy": "modified_by",
    "createdBy": "created_by",
}


_SORT_MAP: dict[str, str] = {
    "id": "id",
    "name": "name",
    "description": "description",
    "modifiedTimeStamp": "modified_time_stamp",
    "creationTimeStamp": "creation_time_stamp",
    "modifiedBy": "modified_by",
    "createdBy": "created_by",
}

_DESC_ALIASES = {"descending", "desc", "d"}
_ASC_ALIASES = {"ascending", "asc", "a"}


def _parse_single_sort(model_class: type, clause: str) -> UnaryExpression:
    direction = "asc"
    field = clause.strip()
    if field.startswith("-"):
        direction = "desc"
        field = field[1:]
    elif field.startswith("+"):
        field = field[1:]
    for sep in (":", " ", "="):
        if sep in field:
            parts = field.split(sep, 1)
            field = parts[0].strip()
            dir_part = parts[1].strip().lower()
            if dir_part in _DESC_ALIASES:
                direction = "desc"
            elif dir_part in _ASC_ALIASES:
                direction = "asc"
            else:
                raise ValueError(f"Unknown sort direction: {dir_part}")
            break
    col_name = _SORT_MAP.get(field)
    if col_name is None:
        raise ValueError(f"Unknown sort field: {field}")
    col = getattr(model_class, col_name)
    return col.desc() if direction == "desc" else col.asc()


def _resolve_sort(model_class: type, sort_by: str) -> list[UnaryExpression]:
    clauses = [c for c in sort_by.split(",") if c.strip()]
    if not clauses:
        raise ValueError("Empty sortBy")
    return [_parse_single_sort(model_class, c) for c in clauses]


def _apply_create_defaults(data: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    data.setdefault("creation_time_stamp", now)
    data.setdefault("modified_time_stamp", now)
    data.setdefault("version", 1)
    return data


def _apply_update_defaults(data: dict[str, Any]) -> dict[str, Any]:
    data["modified_time_stamp"] = datetime.now(timezone.utc)
    if "version" in data and data["version"] is not None:
        data["version"] = int(data["version"]) + 1
    return data


async def create_rule_set(
    db: AsyncSession,
    create_in: RuleSetCreate,
    *,
    parent_folder_uri: str | None = None,
    from_revision_uri: str | None = None,
) -> RuleSet:
    data = create_in.model_dump(by_alias=True, exclude_none=True)
    data = _apply_create_defaults(data)
    data["id"] = str(uuid.uuid4())
    if "ruleSetType" in data:
        data["rule_set_type"] = data.pop("ruleSetType")
    if "testCustomContextUri" in data:
        data["test_custom_context_uri"] = data.pop("testCustomContextUri")
    if "folderType" in data:
        data["folder_type"] = data.pop("folderType")
    if "sourceRevisionUri" in data:
        data["source_revision_uri"] = data.pop("sourceRevisionUri")
    if "majorRevision" in data:
        data["major_revision"] = data.pop("majorRevision")
    if "minorRevision" in data:
        data["minor_revision"] = data.pop("minorRevision")
    if "createdBy" in data:
        data["created_by"] = data.pop("createdBy")
    if "creationTimeStamp" in data:
        data["creation_time_stamp"] = data.pop("creationTimeStamp")
    if "modifiedBy" in data:
        data["modified_by"] = data.pop("modifiedBy")
    if "modifiedTimeStamp" in data:
        data["modified_time_stamp"] = data.pop("modifiedTimeStamp")
    rule_set = RuleSet(**data)
    db.add(rule_set)
    await db.commit()
    await db.refresh(rule_set)
    return rule_set


async def get_rule_set(db: AsyncSession, rule_set_id: str) -> RuleSet | None:
    result = await db.execute(select(RuleSet).where(RuleSet.id == rule_set_id))
    return result.scalar_one_or_none()


async def list_rule_sets(
    db: AsyncSession,
    *,
    filter_condition: Any = None,
    sort_by: str | None = None,
    start: int = 0,
    limit: int = 20,
    parent_folder_uri: str | None = None,
) -> tuple[list[RuleSet], int]:
    stmt = select(RuleSet)
    if filter_condition is not None:
        stmt = stmt.where(filter_condition)
    total_result = await db.execute(select(func.count()).select_from(stmt.subquery()))
    total = total_result.scalar_one()
    if sort_by:
        stmt = stmt.order_by(*_resolve_sort(RuleSet, sort_by))
    stmt = stmt.offset(start).limit(limit)
    result = await db.execute(stmt)
    items = list(result.scalars().all())
    return items, total


async def update_rule_set(
    db: AsyncSession,
    rule_set: RuleSet,
    update_in: RuleSetUpdate,
) -> RuleSet:
    update_data = update_in.model_dump(by_alias=True, exclude_unset=True)
    update_data = _apply_update_defaults(update_data)
    field_map = {
        "ruleSetType": "rule_set_type",
        "testCustomContextUri": "test_custom_context_uri",
        "folderType": "folder_type",
        "sourceRevisionUri": "source_revision_uri",
        "majorRevision": "major_revision",
        "minorRevision": "minor_revision",
        "createdBy": "created_by",
        "creationTimeStamp": "creation_time_stamp",
        "modifiedBy": "modified_by",
        "modifiedTimeStamp": "modified_time_stamp",
    }
    for key, value in list(update_data.items()):
        if key in field_map:
            update_data[field_map[key]] = update_data.pop(key)
    for key, value in update_data.items():
        if hasattr(rule_set, key):
            setattr(rule_set, key, value)
    await db.commit()
    await db.refresh(rule_set)
    return rule_set


async def delete_rule_set(db: AsyncSession, rule_set: RuleSet) -> None:
    await db.delete(rule_set)
    await db.commit()


async def create_rule(
    db: AsyncSession,
    create_in: RuleCreate,
    *,
    rule_set_id: str,
) -> Rule:
    data = create_in.model_dump(by_alias=True, exclude_none=True)
    data = _apply_create_defaults(data)
    data["id"] = str(uuid.uuid4())
    data["rule_set_id"] = rule_set_id
    if "ruleFiredTrackingEnabled" in data:
        data["rule_fired_tracking_enabled"] = data.pop("ruleFiredTrackingEnabled")
    if "commonRuleSetId" in data:
        data["common_rule_set_id"] = data.pop("commonRuleSetId")
    if "commonRuleSetVersionId" in data:
        data["common_rule_set_version_id"] = data.pop("commonRuleSetVersionId")
    if "createdBy" in data:
        data["created_by"] = data.pop("createdBy")
    if "creationTimeStamp" in data:
        data["creation_time_stamp"] = data.pop("creationTimeStamp")
    if "modifiedBy" in data:
        data["modified_by"] = data.pop("modifiedBy")
    if "modifiedTimeStamp" in data:
        data["modified_time_stamp"] = data.pop("modifiedTimeStamp")
    rule = Rule(**data)
    if rule.conditional == "ref" and (rule.common_rule_set_id is None or rule.common_rule_set_id == ""):
        raise ValueError("commonRuleSetId is required when conditional is 'ref'")
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


async def get_rule(db: AsyncSession, rule_set_id: str, rule_id: str) -> Rule | None:
    result = await db.execute(
        select(Rule).where(Rule.id == rule_id, Rule.rule_set_id == rule_set_id)
    )
    return result.scalar_one_or_none()


async def list_rules(
    db: AsyncSession,
    *,
    rule_set_id: str,
    filter_condition: Any = None,
    sort_by: str | None = None,
    start: int = 0,
    limit: int = 20,
) -> tuple[list[Rule], int]:
    stmt = select(Rule).where(Rule.rule_set_id == rule_set_id)
    if filter_condition is not None:
        stmt = stmt.where(filter_condition)
    total_result = await db.execute(select(func.count()).select_from(stmt.subquery()))
    total = total_result.scalar_one()
    if sort_by:
        _SORT_MAP_RULE = _RULE_SORT_MAP
        clauses = [c for c in sort_by.split(",") if c.strip()]
        if not clauses:
            raise ValueError("Empty sortBy")
        order_clauses = []
        for clause in clauses:
            direction = "asc"
            field = clause.strip()
            if field.startswith("-"):
                direction = "desc"
                field = field[1:]
            elif field.startswith("+"):
                field = field[1:]
            for sep in (":", " ", "="):
                if sep in field:
                    parts = field.split(sep, 1)
                    field = parts[0].strip()
                    dir_part = parts[1].strip().lower()
                    if dir_part in _DESC_ALIASES:
                        direction = "desc"
                    elif dir_part in _ASC_ALIASES:
                        direction = "asc"
                    else:
                        raise ValueError(f"Unknown sort direction: {dir_part}")
                    break
            col_name = _SORT_MAP_RULE.get(field)
            if col_name is None:
                raise ValueError(f"Unknown sort field: {field}")
            col = getattr(Rule, col_name)
            order_clauses.append(col.desc() if direction == "desc" else col.asc())
        stmt = stmt.order_by(*order_clauses)
    stmt = stmt.offset(start).limit(limit)
    result = await db.execute(stmt)
    items = list(result.scalars().all())
    return items, total


async def update_rule(
    db: AsyncSession,
    rule: Rule,
    update_in: RuleUpdate,
) -> Rule:
    update_data = update_in.model_dump(by_alias=True, exclude_unset=True)
    update_data = _apply_update_defaults(update_data)
    field_map = {
        "ruleFiredTrackingEnabled": "rule_fired_tracking_enabled",
        "commonRuleSetId": "common_rule_set_id",
        "commonRuleSetVersionId": "common_rule_set_version_id",
        "createdBy": "created_by",
        "creationTimeStamp": "creation_time_stamp",
        "modifiedBy": "modified_by",
        "modifiedTimeStamp": "modified_time_stamp",
    }
    for key, value in list(update_data.items()):
        if key in field_map:
            update_data[field_map[key]] = update_data.pop(key)
    for key, value in update_data.items():
        if hasattr(rule, key):
            setattr(rule, key, value)
    if rule.conditional == "ref" and (rule.common_rule_set_id is None or rule.common_rule_set_id == ""):
        raise ValueError("commonRuleSetId is required when conditional is 'ref'")
    await db.commit()
    await db.refresh(rule)
    return rule


async def delete_rule(db: AsyncSession, rule: Rule) -> None:
    await db.delete(rule)
    await db.commit()