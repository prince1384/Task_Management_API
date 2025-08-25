from fastapi import FastAPI
from app.database.database import Base, engine
from app.models import user, project, task  
from app.routers import auth as auth_router
from app.routers import user as user_router
from app.routers import Project as project_router  
from app.routers import task as task_router
from app.core.auth import JWTUserMiddleware

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Management API", version="1.0.0")

app.add_middleware(JWTUserMiddleware)

app.include_router(auth_router.router)
app.include_router(user_router.router)
app.include_router(project_router.router)
app.include_router(task_router.router)

@app.get("/")
def root():
    return {"message": "Welcome to Task Management API 🚀"}
