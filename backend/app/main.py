from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.modules.identity_organization.presentation.api.auth_router import (
    router as auth_router,
)
from app.modules.identity_organization.presentation.api.invitation_router import (
    acceptance_router,
)
from app.modules.identity_organization.presentation.api.invitation_router import (
    router as invitation_router,
)
from app.modules.identity_organization.presentation.api.organization_router import (
    router as organization_router,
)

app = FastAPI(title="Docket", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "Retry-After",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
    ],
)

app.include_router(
    auth_router,
    prefix="/api/v1",
)

app.include_router(
    organization_router,
    prefix="/api/v1",
)

app.include_router(
    invitation_router,
    prefix="/api/v1",
)

app.include_router(acceptance_router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "healthy"}
