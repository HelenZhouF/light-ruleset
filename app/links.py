from __future__ import annotations

from urllib.parse import urlencode

from fastapi import Request


def build_links(*, request: Request, rule_set_id: str) -> list[dict]:
    base = str(request.base_url).rstrip("/")
    return [
        {"rel": "self", "href": f"{base}/ruleSets/{rule_set_id}"},
        {"rel": "update", "href": f"{base}/ruleSets/{rule_set_id}"},
        {"rel": "delete", "href": f"{base}/ruleSets/{rule_set_id}"},
        {"rel": "revisions", "href": f"{base}/ruleSets/{rule_set_id}/revisions"},
        {"rel": "code", "href": f"{base}/ruleSets/{rule_set_id}/code"},
        {"rel": "mappedCode", "href": f"{base}/ruleSets/{rule_set_id}/mappedCode"},
        {"rel": "order", "href": f"{base}/ruleSets/{rule_set_id}/order"},
    ]


def build_collection_links(*, request: Request, start: int, limit: int, count: int) -> list[dict]:
    base = str(request.base_url).rstrip("/")
    base_path = f"{base}/ruleSets"
    links: list[dict] = [{"rel": "self", "href": f"{base_path}?start={start}&limit={limit}"}]
    if start + limit < count:
        links.append({"rel": "next", "href": f"{base_path}?start={start + limit}&limit={limit}"})
    if start > 0:
        prev = max(0, start - limit)
        links.append({"rel": "prev", "href": f"{base_path}?start={prev}&limit={limit}"})
    return links


def build_rule_links(*, request: Request, rule_set_id: str, rule_id: str) -> list[dict]:
    base = str(request.base_url).rstrip("/")
    base_path = f"{base}/ruleSets/{rule_set_id}/rules/{rule_id}"
    return [
        {"rel": "self", "href": base_path},
        {"rel": "update", "href": base_path},
        {"rel": "delete", "href": base_path},
        {"rel": "ruleDetails", "href": f"{base_path}/details"},
        {"rel": "validationDetails", "href": f"{base_path}/validationDetails"},
    ]


def build_rule_collection_links(
    *, request: Request, rule_set_id: str, start: int, limit: int, count: int
) -> list[dict]:
    base = str(request.base_url).rstrip("/")
    base_path = f"{base}/ruleSets/{rule_set_id}/rules"
    links: list[dict] = [{"rel": "self", "href": f"{base_path}?start={start}&limit={limit}"}]
    if start + limit < count:
        links.append({"rel": "next", "href": f"{base_path}?start={start + limit}&limit={limit}"})
    if start > 0:
        prev = max(0, start - limit)
        links.append({"rel": "prev", "href": f"{base_path}?start={prev}&limit={limit}"})
    return links