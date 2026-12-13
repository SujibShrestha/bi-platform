from fastapi import FastAPI
from app.routes.upload import router as upload_router
from app.routes.ask import router as ask_router
from app.routes.tables import router as tables_router
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="BI Platform API")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(ask_router)
app.include_router(tables_router)


