from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import (
    create_rule,
    delete_rule,
    get_rule,
    list_rules,
    update_rule,
)
from ..crud import get_rule_set
from ..database import get_db
from ..etag import generate_etag, validate_if_match
from ..filter_parser import parse_filter
from ..links import build_rule_collection_links, build_rule_links
from ..models import Rule
from ..schemas import (
    RuleCreate,
    RuleUpdate,
)

router = APIRouter(tags=["rules"])

COLLECTION_MEDIA = "application/vnd.abc.collection+json"
SINGLE_MEDIA = "application/vnd.abc.business.rule+json"


def _to_response(obj: Rule) -> dict:
    return {
        "id": obj.id,
        "name": obj.name,
        "description": obj.description,
        "conditional": obj.conditional,
        "ruleFiredTrackingEnabled": obj.rule_fired_tracking_enabled,
        "status": obj.status,
        "commonRuleSetId": obj.common_rule_set_id,
        "commonRuleSetVersionId": obj.common_rule_set_version_id,
        "links": obj.links,
        "version": obj.version,
        "createdBy": obj.created_by,
        "creationTimeStamp": obj.creation_time_stamp.isoformat() if obj.creation_time_stamp else None,
        "modifiedBy": obj.modified_by,
        "modifiedTimeStamp": obj.modified_time_stamp.isoformat() if obj.modified_time_stamp else None,
    }


async def _ensure_rule_set_exists(db: AsyncSession, rule_set_id: str) -> None:
    rule_set = await get_rule_set(db, rule_set_id)
    if rule_set is None:
        raise HTTPException(status_code=404, detail="RuleSet not found")


@router.get("/ruleSets/{ruleSetId}/rules", response_class=JSONResponse)
async def list_rules_endpoint(
    request: Request,
    ruleSetId: str,
    filter: str | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    start: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
    createVariables: bool | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    await _ensure_rule_set_exists(db, ruleSetId)
    filter_condition = None
    if filter:
        try:
            filter_condition = parse_filter(filter, Rule)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid filter: {exc}")
    try:
        items, total = await list_rules(
            db,
            rule_set_id=ruleSetId,
            filter_condition=filter_condition,
            sort_by=sortBy,
            start=start,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid sortBy: {exc}")
    data = [_to_response(item) for item in items]
    for item_data, item_obj in zip(data, items):
        item_data["links"] = build_rule_links(
            request=request, rule_set_id=ruleSetId, rule_id=item_obj.id
        )
    links = build_rule_collection_links(
        request=request, rule_set_id=ruleSetId, start=start, limit=limit, count=total
    )
    body = {"items": data, "count": total, "start": start, "limit": limit, "links": links}
    return JSONResponse(content=body, media_type=COLLECTION_MEDIA)


@router.post("/ruleSets/{ruleSetId}/rules", status_code=status.HTTP_201_CREATED)
async def create_rule_endpoint(
    request: Request,
    ruleSetId: str,
    body: RuleCreate,
    createVariables: bool | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    await _ensure_rule_set_exists(db, ruleSetId)
    try:
        obj = await create_rule(db, body, rule_set_id=ruleSetId)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    data = _to_response(obj)
    data["links"] = build_rule_links(request=request, rule_set_id=ruleSetId, rule_id=obj.id)
    response = JSONResponse(
        content=data,
        status_code=status.HTTP_201_CREATED,
        media_type=SINGLE_MEDIA,
    )
    response.headers["Location"] = (
        str(request.base_url).rstrip("/") + f"/ruleSets/{ruleSetId}/rules/{obj.id}"
    )
    response.headers["ETag"] = f'"{etag}"'
    return response


@router.get("/ruleSets/{ruleSetId}/rules/{rid}")
async def get_rule_endpoint(
    request: Request,
    ruleSetId: str,
    rid: str,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    await _ensure_rule_set_exists(db, ruleSetId)
    obj = await get_rule(db, ruleSetId, rid)
    if obj is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    data = _to_response(obj)
    data["links"] = build_rule_links(request=request, rule_set_id=ruleSetId, rule_id=obj.id)
    response = JSONResponse(content=data, media_type=SINGLE_MEDIA)
    response.headers["ETag"] = f'"{etag}"'
    if obj.modified_time_stamp:
        response.headers["Last-Modified"] = obj.modified_time_stamp.strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )
    return response


@router.put("/ruleSets/{ruleSetId}/rules/{rid}")
async def update_rule_endpoint(
    request: Request,
    ruleSetId: str,
    rid: str,
    body: RuleUpdate,
    if_match: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    await _ensure_rule_set_exists(db, ruleSetId)
    obj = await get_rule(db, ruleSetId, rid)
    if obj is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    current_etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    validate_if_match(if_match, current_etag=current_etag)
    try:
        updated = await update_rule(db, obj, body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    new_etag = generate_etag(
        entity_id=updated.id,
        version=updated.version,
        modified_time_stamp=updated.modified_time_stamp,
    )
    data = _to_response(updated)
    data["links"] = build_rule_links(request=request, rule_set_id=ruleSetId, rule_id=updated.id)
    response = JSONResponse(content=data, media_type=SINGLE_MEDIA)
    response.headers["ETag"] = f'"{new_etag}"'
    if updated.modified_time_stamp:
        response.headers["Last-Modified"] = updated.modified_time_stamp.strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )
    return response


@router.delete("/ruleSets/{ruleSetId}/rules/{rid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule_endpoint(
    ruleSetId: str,
    rid: str,
    if_match: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await _ensure_rule_set_exists(db, ruleSetId)
    obj = await get_rule(db, ruleSetId, rid)
    if obj is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    current_etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    validate_if_match(if_match, current_etag=current_etag)
    await delete_rule(db, obj)
    return Response(status_code=status.HTTP_204_NO_CONTENT)