from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DataType = Literal[
    "string", "decimal", "integer", "date", "datetime", "dataGrid", "boolean", "any"
]
Direction = Literal["input", "output", "inOut", "none"]
RuleSetType = Literal["assignment", "filtering"]
ConditionalType = Literal["if", "elseif", "or", "ref"]
RuleStatus = Literal["valid", "error"]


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


class RuleCreate(BaseModel):
    name: str
    description: str | None = None
    conditional: ConditionalType = "if"
    ruleFiredTrackingEnabled: bool
    status: RuleStatus | None = None
    commonRuleSetId: str | None = None
    commonRuleSetVersionId: str | None = None
    links: list[dict] | None = None
    version: int | None = None

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    @field_validator("conditional", mode="before")
    @classmethod
    def validate_conditional(cls, v: Any) -> Any:
        if v is None:
            return "if"
        if v not in {"if", "elseif", "or", "ref"}:
            raise ValueError("conditional must be one of: if, elseif, or, ref")
        return v

    @model_validator(mode="after")
    def check_common_rule_set_id(self) -> "RuleCreate":
        if self.conditional == "ref" and (self.commonRuleSetId is None or self.commonRuleSetId == ""):
            raise ValueError("commonRuleSetId is required when conditional is 'ref'")
        return self


class RuleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    conditional: ConditionalType | None = None
    ruleFiredTrackingEnabled: bool | None = None
    commonRuleSetId: str | None = None
    commonRuleSetVersionId: str | None = None
    links: list[dict] | None = None
    version: int | None = None

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    @field_validator("conditional", mode="before")
    @classmethod
    def validate_conditional(cls, v: Any) -> Any:
        if v is not None and v not in {"if", "elseif", "or", "ref"}:
            raise ValueError("conditional must be one of: if, elseif, or, ref")
        return v

    @model_validator(mode="after")
    def check_common_rule_set_id(self) -> "RuleUpdate":
        if self.conditional == "ref":
            if "commonRuleSetId" in self.model_fields_set:
                if self.commonRuleSetId is None or self.commonRuleSetId == "":
                    raise ValueError("commonRuleSetId is required when conditional is 'ref'")
        return self


class RuleResponse(BaseModel):
    id: str
    name: str
    description: str | None = None
    conditional: ConditionalType
    ruleFiredTrackingEnabled: bool
    status: RuleStatus
    commonRuleSetId: str | None = None
    commonRuleSetVersionId: str | None = None
    links: list[dict] | None = None
    version: int
    createdBy: str | None = None
    creationTimeStamp: datetime | None = None
    modifiedBy: str | None = None
    modifiedTimeStamp: datetime | None = None

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class RuleCollectionResponse(BaseModel):
    items: list[RuleResponse]
    count: int
    start: int
    limit: int
    links: list[dict]