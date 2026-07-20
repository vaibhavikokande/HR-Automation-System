from fastapi import APIRouter

from app.api.v1 import analytics, auth, dashboard, export, interviews, job_descriptions, pipeline, resumes, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(job_descriptions.router)
api_router.include_router(resumes.router)
api_router.include_router(export.router)
api_router.include_router(pipeline.router)
api_router.include_router(dashboard.router)
api_router.include_router(analytics.router)
api_router.include_router(interviews.router)
api_router.include_router(users.router)
