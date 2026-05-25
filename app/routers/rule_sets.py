from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import (
    create_rule_set,
    delete_rule_set,
    get_rule_set,
    list_rule_sets,
    update_rule_set,
)
from ..database import get_db
from ..etag import generate_etag, validate_if_match
from ..filter_parser import parse_filter
from ..links import build_collection_links, build_links
from ..models import RuleSet
from ..schemas import (
    CollectionResponse,
    RuleSetCreate,
    RuleSetResponse,
    RuleSetUpdate,
)

router = APIRouter(prefix="/ruleSets", tags=["ruleSets"])

COLLECTION_MEDIA = "application/vnd.abc.collection+json"
SINGLE_MEDIA = "application/vnd.abc.business.rule.set+json"


def _to_response(obj: RuleSet) -> dict:
    return {
        "id": obj.id,
        "name": obj.name,
        "ruleSetType": obj.rule_set_type,
        "description": obj.description,
        "signature": obj.signature,
        "testCustomContextUri": obj.test_custom_context_uri,
        "folderType": obj.folder_type,
        "sourceRevisionUri": obj.source_revision_uri,
        "majorRevision": obj.major_revision,
        "minorRevision": obj.minor_revision,
        "checkout": obj.checkout,
        "locked": obj.locked,
        "createdBy": obj.created_by,
        "creationTimeStamp": obj.creation_time_stamp.isoformat() if obj.creation_time_stamp else None,
        "modifiedBy": obj.modified_by,
        "modifiedTimeStamp": obj.modified_time_stamp.isoformat() if obj.modified_time_stamp else None,
        "links": obj.links,
        "version": obj.version,
    }


@router.get("", response_class=JSONResponse)
async def list_rule_sets_endpoint(
    request: Request,
    filter: str | None = Query(default=None),
    sortBy: str | None = Query(default=None),
    start: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
    parentFolderUri: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    filter_condition = None
    if filter:
        try:
            filter_condition = parse_filter(filter, RuleSet)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid filter: {exc}")
    try:
        items, total = await list_rule_sets(
            db,
            filter_condition=filter_condition,
            sort_by=sortBy,
            start=start,
            limit=limit,
            parent_folder_uri=parentFolderUri,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid sortBy: {exc}")
    data = [_to_response(item) for item in items]
    for item_data, item_obj in zip(data, items):
        item_data["links"] = build_links(request=request, rule_set_id=item_obj.id)
    links = build_collection_links(request=request, start=start, limit=limit, count=total)
    body = {"items": data, "count": total, "start": start, "limit": limit, "links": links}
    return JSONResponse(content=body, media_type=COLLECTION_MEDIA)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_rule_set_endpoint(
    request: Request,
    body: RuleSetCreate,
    parentFolderUri: str | None = Query(default=None),
    fromRevisionUri: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    obj = await create_rule_set(
        db,
        body,
        parent_folder_uri=parentFolderUri,
        from_revision_uri=fromRevisionUri,
    )
    etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    data = _to_response(obj)
    data["links"] = build_links(request=request, rule_set_id=obj.id)
    response = JSONResponse(
        content=data,
        status_code=status.HTTP_201_CREATED,
        media_type=SINGLE_MEDIA,
    )
    response.headers["Location"] = str(request.base_url).rstrip("/") + f"/ruleSets/{obj.id}"
    response.headers["ETag"] = f'"{etag}"'
    return response


@router.head("/{ruleSetId}")
async def head_rule_set_endpoint(
    ruleSetId: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    obj = await get_rule_set(db, ruleSetId)
    if obj is None:
        raise HTTPException(status_code=404, detail="RuleSet not found")
    etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    headers = {
        "ETag": f'"{etag}"',
        "Last-Modified": obj.modified_time_stamp.strftime("%a, %d %b %Y %H:%M:%S GMT")
        if obj.modified_time_stamp
        else "",
    }
    return Response(status_code=200, headers=headers)


@router.get("/{ruleSetId}")
async def get_rule_set_endpoint(
    request: Request,
    ruleSetId: str,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    obj = await get_rule_set(db, ruleSetId)
    if obj is None:
        raise HTTPException(status_code=404, detail="RuleSet not found")
    etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    data = _to_response(obj)
    data["links"] = build_links(request=request, rule_set_id=obj.id)
    response = JSONResponse(content=data, media_type=SINGLE_MEDIA)
    response.headers["ETag"] = f'"{etag}"'
    if obj.modified_time_stamp:
        response.headers["Last-Modified"] = obj.modified_time_stamp.strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )
    return response


@router.put("/{ruleSetId}")
async def update_rule_set_endpoint(
    request: Request,
    ruleSetId: str,
    body: RuleSetUpdate,
    if_match: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    obj = await get_rule_set(db, ruleSetId)
    if obj is None:
        raise HTTPException(status_code=404, detail="RuleSet not found")
    current_etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    validate_if_match(if_match, current_etag=current_etag)
    updated = await update_rule_set(db, obj, body)
    new_etag = generate_etag(
        entity_id=updated.id,
        version=updated.version,
        modified_time_stamp=updated.modified_time_stamp,
    )
    data = _to_response(updated)
    data["links"] = build_links(request=request, rule_set_id=updated.id)
    response = JSONResponse(content=data, media_type=SINGLE_MEDIA)
    response.headers["ETag"] = f'"{new_etag}"'
    if updated.modified_time_stamp:
        response.headers["Last-Modified"] = updated.modified_time_stamp.strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )
    return response


@router.delete("/{ruleSetId}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule_set_endpoint(
    ruleSetId: str,
    if_match: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> Response:
    obj = await get_rule_set(db, ruleSetId)
    if obj is None:
        raise HTTPException(status_code=404, detail="RuleSet not found")
    current_etag = generate_etag(
        entity_id=obj.id,
        version=obj.version,
        modified_time_stamp=obj.modified_time_stamp,
    )
    validate_if_match(if_match, current_etag=current_etag)
    await delete_rule_set(db, obj)
    return Response(status_code=status.HTTP_204_NO_CONTENT)