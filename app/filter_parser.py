from __future__ import annotations

import re
from typing import Any

from sqlalchemy import and_, or_, not_, ColumnElement
from sqlalchemy.orm import InstrumentedAttribute


_COLUMN_MAP: dict[str, str] = {
    "name": "name",
    "ruleSetType": "rule_set_type",
    "description": "description",
    "testCustomContextUri": "test_custom_context_uri",
    "folderType": "folder_type",
    "sourceRevisionUri": "source_revision_uri",
    "majorRevision": "major_revision",
    "minorRevision": "minor_revision",
    "checkout": "checkout",
    "locked": "locked",
    "createdBy": "created_by",
    "creationTimeStamp": "creation_time_stamp",
    "modifiedBy": "modified_by",
    "modifiedTimeStamp": "modified_time_stamp",
    "version": "version",
}

_RULE_COLUMN_MAP: dict[str, str] = {
    "name": "name",
    "description": "description",
    "conditional": "conditional",
    "ruleFiredTrackingEnabled": "rule_fired_tracking_enabled",
    "status": "status",
    "commonRuleSetId": "common_rule_set_id",
    "commonRuleSetVersionId": "common_rule_set_version_id",
    "createdBy": "created_by",
    "creationTimeStamp": "creation_time_stamp",
    "modifiedBy": "modified_by",
    "modifiedTimeStamp": "modified_time_stamp",
    "version": "version",
}

_MODEL_COLUMN_MAPS: dict[str, dict[str, str]] = {
    "RuleSet": _COLUMN_MAP,
    "Rule": _RULE_COLUMN_MAP,
}


def _resolve_column(model_class: type, field: str) -> InstrumentedAttribute:
    column_map = _MODEL_COLUMN_MAPS.get(model_class.__name__, _COLUMN_MAP)
    col_name = column_map.get(field)
    if col_name is None:
        raise ValueError(f"Unknown filter field: {field}")
    return getattr(model_class, col_name)


def _tokenize(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    i = 0
    while i < len(text):
        if text[i].isspace():
            i += 1
            continue
        if text[i] == "(":
            tokens.append(("LPAR", "("))
            i += 1
        elif text[i] == ")":
            tokens.append(("RPAR", ")"))
            i += 1
        elif text[i] == ",":
            tokens.append(("COMMA", ","))
            i += 1
        elif text[i] == "'":
            j = i + 1
            while j < len(text) and text[j] != "'":
                j += 1
            tokens.append(("STRING", text[i + 1 : j]))
            i = j + 1
        elif text[i].isdigit() or (text[i] == "-" and i + 1 < len(text) and text[i + 1].isdigit()):
            j = i
            while j < len(text) and (text[j].isdigit() or text[j] in ".-"):
                j += 1
            num_str = text[i:j]
            if "." in num_str:
                tokens.append(("FLOAT", num_str))
            else:
                tokens.append(("INT", num_str))
            i = j
        elif text[i].isalpha() or text[i] == "_":
            j = i
            while j < len(text) and (text[j].isalnum() or text[j] in "_"):
                j += 1
            word = text[i:j]
            upper = word.lower()
            if upper in {"eq", "ne", "gt", "lt", "ge", "le"}:
                tokens.append(("OP", upper))
            elif upper in {"and", "or", "not", "contains", "startswith", "endswith"}:
                tokens.append(("KW", upper))
            elif upper == "true":
                tokens.append(("BOOL", "true"))
            elif upper == "false":
                tokens.append(("BOOL", "false"))
            elif upper in {"null", "none"}:
                tokens.append(("NULL", "null"))
            else:
                tokens.append(("IDENT", word))
            i = j
        else:
            raise ValueError(f"Unexpected character at position {i}: {text[i]!r}")
    tokens.append(("EOF", ""))
    return tokens


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]], model_class: type):
        self.tokens = tokens
        self.pos = 0
        self.model_class = model_class

    def _current(self) -> tuple[str, str]:
        return self.tokens[self.pos]

    def _eat(self, expected_type: str) -> str:
        tok = self._current()
        if tok[0] != expected_type:
            raise ValueError(f"Expected {expected_type} but got {tok[0]} ({tok[1]!r})")
        self.pos += 1
        return tok[1]

    def parse(self) -> ColumnElement[bool]:
        result = self._or_expr()
        if self._current()[0] != "EOF":
            raise ValueError(f"Unexpected token after expression: {self._current()}")
        return result

    def _or_expr(self) -> ColumnElement[bool]:
        left = self._and_expr()
        while self._current()[0] == "KW" and self._current()[1] == "or":
            self.pos += 1
            right = self._and_expr()
            left = or_(left, right)
        return left

    def _and_expr(self) -> ColumnElement[bool]:
        left = self._not_expr()
        while self._current()[0] == "KW" and self._current()[1] == "and":
            self.pos += 1
            right = self._not_expr()
            left = and_(left, right)
        return left

    def _not_expr(self) -> ColumnElement[bool]:
        if self._current()[0] == "KW" and self._current()[1] == "not":
            self.pos += 1
            expr = self._not_expr()
            return not_(expr)
        return self._primary()

    def _primary(self) -> ColumnElement[bool]:
        tok = self._current()
        if tok[0] == "LPAR":
            self.pos += 1
            expr = self._or_expr()
            self._eat("RPAR")
            return expr
        if tok[0] == "KW" and tok[1] in {"contains", "startswith", "endswith"}:
            return self._func_call()
        if tok[0] == "IDENT":
            return self._comparison()
        raise ValueError(f"Unexpected token in expression: {tok}")

    def _func_call(self) -> ColumnElement[bool]:
        func_name = self._eat("KW")
        self._eat("LPAR")
        ident = self._eat("IDENT")
        self._eat("COMMA")
        value = self._eat("STRING")
        self._eat("RPAR")
        col = _resolve_column(self.model_class, ident)
        if func_name == "contains":
            return col.contains(value)
        if func_name == "startswith":
            return col.startswith(value)
        if func_name == "endswith":
            return col.endswith(value)
        raise ValueError(f"Unknown function: {func_name}")

    def _comparison(self) -> ColumnElement[bool]:
        ident = self._eat("IDENT")
        op = self._eat("OP")
        col = _resolve_column(self.model_class, ident)
        value_tok = self._current()
        if value_tok[0] == "STRING":
            self.pos += 1
            value: Any = value_tok[1]
        elif value_tok[0] == "INT":
            self.pos += 1
            value = int(value_tok[1])
        elif value_tok[0] == "FLOAT":
            self.pos += 1
            value = float(value_tok[1])
        elif value_tok[0] == "BOOL":
            self.pos += 1
            value = value_tok[1] == "true"
        elif value_tok[0] == "NULL":
            self.pos += 1
            value = None
        else:
            raise ValueError(f"Expected value but got {value_tok}")
        if op == "eq":
            return col == value
        if op == "ne":
            return col != value
        if op == "gt":
            return col > value
        if op == "lt":
            return col < value
        if op == "ge":
            return col >= value
        if op == "le":
            return col <= value
        raise ValueError(f"Unknown operator: {op}")


def parse_filter(filter_str: str, model_class: type) -> ColumnElement[bool] | None:
    if not filter_str or not filter_str.strip():
        return None
    tokens = _tokenize(filter_str)
    parser = _Parser(tokens, model_class)
    return parser.parse()