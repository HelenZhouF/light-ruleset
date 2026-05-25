from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DataType = Literal[
    "string", "decimal", "integer", "date", "datetime", "dataGrid", "boolean", "any"
]
Direction = Literal["input", "output", "inOut", "none"]
RuleSetType = Literal["assignment", "filtering"]


class SignatureItem(BaseModel):
    name: str
    dataType: DataType
    direction: Direction
    defaultValue: Any | None = None
    length: int | None = None
    dataGridExtension: Any | None = None
    generateDataGridColumns: bool | None = None
    globalVariableId: str | None = None
    legacy: Any | None = None

    model_config = ConfigDict(populate_by_name=True, extra="allow")


class RuleSetCreate(BaseModel):
    name: str
    ruleSetType: RuleSetType = "assignment"
    description: str | None = None
    signature: list[SignatureItem]
    testCustomContextUri: str | None = None
    folderType: str | None = None
    sourceRevisionUri: str | None = None
    majorRevision: int | None = None
    minorRevision: int | None = None
    checkout: bool | None = None
    locked: bool | None = None
    createdBy: str | None = None
    creationTimeStamp: datetime | None = None
    modifiedBy: str | None = None
    modifiedTimeStamp: datetime | None = None
    links: list[dict] | None = None
    version: int | None = None

    model_config = ConfigDict(populate_by_name=True, extra="allow")


class RuleSetUpdate(BaseModel):
    name: str | None = None
    ruleSetType: RuleSetType | None = None
    description: str | None = None
    signature: list[SignatureItem] | None = None
    testCustomContextUri: str | None = None
    folderType: str | None = None
    sourceRevisionUri: str | None = None
    majorRevision: int | None = None
    minorRevision: int | None = None
    checkout: bool | None = None
    locked: bool | None = None
    createdBy: str | None = None
    creationTimeStamp: datetime | None = None
    modifiedBy: str | None = None
    modifiedTimeStamp: datetime | None = None
    links: list[dict] | None = None
    version: int | None = None

    model_config = ConfigDict(populate_by_name=True, extra="allow")


class RuleSetResponse(BaseModel):
    id: str
    name: str
    ruleSetType: RuleSetType
    description: str | None = None
    signature: list[SignatureItem]
    testCustomContextUri: str | None = None
    folderType: str | None = None
    sourceRevisionUri: str | None = None
    majorRevision: int | None = None
    minorRevision: int | None = None
    checkout: bool | None = None
    locked: bool | None = None
    createdBy: str | None = None
    creationTimeStamp: datetime | None = None
    modifiedBy: str | None = None
    modifiedTimeStamp: datetime | None = None
    links: list[dict] | None = None
    version: int

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class CollectionResponse(BaseModel):
    items: list[RuleSetResponse]
    count: int
    start: int
    limit: int
    links: list[dict]