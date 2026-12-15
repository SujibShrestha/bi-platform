from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.ask import router as ask_router
from app.routes.auth import router as auth_router
from app.routes.chats import router as chats_router
from app.routes.upload import router as upload_router
from app.services.auth import init_tables
from app.services.chats import migrate_storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_tables()
    migrate_storage()
    yield


app = FastAPI(title="BI Platform API", lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth")
app.include_router(chats_router)
app.include_router(upload_router)
app.include_router(ask_router)
