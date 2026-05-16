from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from app.api.v1 import analyze, multi

app = FastAPI(title="Decode", description="Chat conversation analyzer")

app.include_router(analyze.router)
app.include_router(multi.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
