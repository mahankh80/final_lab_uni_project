from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseSchema):
    message: str


class HealthResponse(BaseSchema):
    status: str = "ok"
    app_name: str
    version: str
    environment: str


class ErrorResponse(BaseSchema):
    success: bool = False
    message: str
    data: None = None
    errors: dict | list = Field(default_factory=dict)


class ApiResponse(BaseSchema, Generic[T]):
    success: bool = True
    message: str = "Success"
    data: T | None = None
    errors: dict | list | None = None


class PaginatedResponse(BaseSchema, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int
