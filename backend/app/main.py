from fastapi import FastAPI
from app.routes.upload import router as upload_router



app = FastAPI(title="BI Platform API")

app.include_router(upload_router)


