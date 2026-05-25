from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, JSON, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class RuleSet(Base):
    __tablename__ = "rule_sets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    rule_set_type: Mapped[str] = mapped_column(String(50), nullable=False, default="assignment")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    signature: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    test_custom_context_uri: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    folder_type: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_revision_uri: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    major_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    minor_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checkout: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    locked: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    creation_time_stamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    modified_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    modified_time_stamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    links: Mapped[list | None] = mapped_column(JSON, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    rules: Mapped[list["Rule"]] = relationship(back_populates="rule_set", cascade="all, delete-orphan")


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    rule_set_id: Mapped[str] = mapped_column(String(36), ForeignKey("rule_sets.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    conditional: Mapped[str] = mapped_column(String(10), nullable=False, default="if")
    rule_fired_tracking_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="valid")
    common_rule_set_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    common_rule_set_version_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    links: Mapped[list | None] = mapped_column(JSON, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    creation_time_stamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    modified_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    modified_time_stamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    rule_set: Mapped[RuleSet] = relationship(back_populates="rules")