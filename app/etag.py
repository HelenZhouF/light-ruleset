import hashlib
import json
from datetime import datetime

from fastapi import Header, HTTPException, status


def generate_etag(*, entity_id: str, version: int, modified_time_stamp: datetime | None) -> str:
    raw = f"{entity_id}:{version}:{modified_time_stamp.isoformat() if modified_time_stamp else ''}"
    return hashlib.md5(raw.encode()).hexdigest()


def validate_if_match(
    if_match: str | None = Header(default=None),
    *,
    current_etag: str,
) -> None:
    if if_match is None:
        raise HTTPException(
            status_code=status.HTTP_428_PRECONDITION_REQUIRED,
            detail="If-Match header is required",
        )
    if if_match.strip('"') != current_etag:
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail="ETag does not match",
        )