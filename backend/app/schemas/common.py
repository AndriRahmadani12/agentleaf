from pydantic import BaseModel


class ResponseEnvelope[T](BaseModel):
    data: T
