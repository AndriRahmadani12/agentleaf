import re

from pydantic import BaseModel

NON_SLUG = re.compile(r"[^a-z0-9]+")
MAX_SHORT_SLUG_CHARS = 24


def short_slug(value: str) -> str:
    slug = NON_SLUG.sub("-", value.lower()).strip("-")
    if not slug:
        raise ValueError("Pick a name made of letters or digits.")
    if len(slug) > MAX_SHORT_SLUG_CHARS:
        raise ValueError(f"This name is too long, keep it to {MAX_SHORT_SLUG_CHARS} characters.")
    return slug


class ResponseEnvelope[T](BaseModel):
    data: T
