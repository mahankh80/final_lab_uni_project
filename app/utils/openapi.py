from fastapi.openapi.utils import get_openapi

from app.core.config import get_settings


def custom_openapi(app):
    if app.openapi_schema:
        return app.openapi_schema

    settings = get_settings()
    schema = get_openapi(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Service Booking and Management System API. "
            "Authenticate with Bearer JWT from POST /api/v1/auth/login."
        ),
        routes=app.routes,
    )
    schema["tags"] = [
        {"name": "Authentication", "description": "Register, login, refresh, logout"},
        {"name": "Users", "description": "Profile and account management"},
        {"name": "Providers", "description": "Provider profiles and public pages"},
        {"name": "Categories", "description": "Service categories"},
        {"name": "Services", "description": "Service catalog and search"},
        {"name": "Bookings", "description": "Customer booking workflow"},
        {"name": "Payments", "description": "Mock payment processing"},
        {"name": "Reviews", "description": "Service reviews"},
        {"name": "Notifications", "description": "In-app notifications"},
        {"name": "Reports", "description": "PDF reports and receipts"},
        {"name": "Admin Dashboard", "description": "Platform statistics"},
        {"name": "Provider Dashboard", "description": "Provider statistics"},
    ]
    schema.setdefault("components", {}).setdefault("securitySchemes", {})["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    app.openapi_schema = schema
    return app.openapi_schema
