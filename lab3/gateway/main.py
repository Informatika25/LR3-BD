import os
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")
app = FastAPI()


class ItemIn(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    quantity: int = Field(ge=0)

class ItemUpdate(BaseModel):
    quantity: int = Field(ge=0)


async def forward(method, path, payload=None):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.request(
                method, CATALOG_URL + path, json=payload
            )
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()
        )
    except (httpx.RequestError, ValueError):
        raise HTTPException(
            status_code=503, detail="Сервис каталога недоступен"
        )


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/items")
async def items(min_quantity: int = Query(default=0, ge=0)):
    return await forward("GET", f"/items?min_quantity={min_quantity}")


@app.post("/api/items")
async def add_item(item: ItemIn):
    return await forward("POST", "/items", item.model_dump())

@app.patch("/api/items/{item_id}")
async def update_item(item_id: int, item: ItemUpdate):
    return await forward(
        "PATCH",
        f"/items/{item_id}",
        item.model_dump()
    )

@app.get("/api/status")
async def status():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{CATALOG_URL}/healthz")
            response.raise_for_status()

        return {
            "status": "ok",
            "catalog": "ok"
        }

    except (httpx.RequestError, httpx.HTTPStatusError):
        raise HTTPException(
            status_code=503,
            detail="Сервис временно недоступен"
        )