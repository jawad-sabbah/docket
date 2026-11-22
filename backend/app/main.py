from fastapi import FastAPI

from app.modules.identity_organization.presentation.api.auth_router import (
    router as auth_router,
)
from app.modules.identity_organization.presentation.api.organization_router import (
    router as organization_router,
)

app = FastAPI(title="Docket", version="0.1.0")


app.include_router(
    auth_router,
    prefix="/api/v1",
)

app.include_router(
    organization_router,
    prefix="/api/v1",
)


@app.get("/health")
def health_check():
    return {"status": "healthy"}
