import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Annotated
from fastapi import FastAPI, Depends, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from app import db, service

@asynccontextmanager
async def lifespan(app):
    if not os.getenv('BANK_API_KEY'):
        raise RuntimeError('Configure BANK_API_KEY antes de iniciar')
    db.initialize()
    yield


def authorize(x_api_key: Annotated[str, Header()] = ''):
    if not secrets.compare_digest(x_api_key.encode(), os.environ['BANK_API_KEY'].encode()):
        raise HTTPException(401,'Credencial inválida')

app = FastAPI(title='BankCore', version='1.0.0', lifespan=lifespan, dependencies=[Depends(authorize)])

@app.exception_handler(sqlite3.OperationalError)
async def database_error(request, exc):
    return JSONResponse(status_code=503, content={'detail':'Banco temporariamente indisponível'}, headers={'Retry-After':'2'})

class Client(BaseModel):
    name: str = Field(min_length=1,max_length=120)

class Account(BaseModel):
    client_id: str

class Movement(BaseModel):
    kind: Literal['credit','debit']
    amount: int = Field(strict=True,gt=0,le=service.LIMIT,description='Valor em centavos')

@app.post('/clients',status_code=201)
def create_client(body: Client):
    return service.create_client(body.name)

@app.post('/accounts',status_code=201)
def create_account(body: Account):
    return service.create_account(body.client_id)

@app.post('/accounts/{account_id}/movements')
def move(account_id: str, body: Movement, idempotency_key: Annotated[str, Header(min_length=1,max_length=128)]):
    return service.move(account_id,idempotency_key,body.kind,body.amount)

@app.get('/clients/{client_id}/balance')
def balance(client_id: str, at: datetime | None = None):
    if at is not None and at.utcoffset() is None:
        raise HTTPException(422,'Informe fuso horário')
    return service.balance(client_id,at.astimezone(timezone.utc).isoformat(timespec='microseconds') if at else None)

@app.get('/accounts/{account_id}/movements')
def statement(account_id: str, limit: int = Query(50,ge=1,le=100), offset: int = Query(0,ge=0)):
    return service.statement(account_id,limit,offset)
