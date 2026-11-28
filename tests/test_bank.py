from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def api(tmp_path,monkeypatch):
    monkeypatch.setenv('BANK_DB',str(tmp_path/'test.db'))
    monkeypatch.setenv('BANK_API_KEY','test-key')
    with TestClient(app,headers={'X-API-Key':'test-key'}) as client:
        cid=client.post('/clients',json={'name':'Cliente teste'}).json()['id']
        aid=client.post('/accounts',json={'client_id':cid}).json()['id']
        yield client,cid,aid


def move(api,key,kind,amount):
    client,_,aid=api
    return client.post(f'/accounts/{aid}/movements',json={'kind':kind,'amount':amount},headers={'Idempotency-Key':key})


def test_history_and_replay(api):
    client,cid,_=api
    first=move(api,'a','credit',10000)
    assert first.status_code==200
    assert move(api,'a','credit',10000).json()==first.json()
    assert move(api,'a','credit',1).status_code==409
    at=datetime.now(timezone.utc).isoformat()
    assert move(api,'b','debit',3000).status_code==200
    assert client.get(f'/clients/{cid}/balance').json()['balance']==7000
    assert client.get(f'/clients/{cid}/balance',params={'at':at}).json()['balance']==10000


def test_validation(api):
    assert move(api,'a','debit',1).status_code==409
    assert move(api,'b','credit',-1).status_code==422
    assert move(api,'c','credit',1.5).status_code==422


def test_concurrency(api):
    assert move(api,'seed','credit',100).status_code==200
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes=list(pool.map(lambda i:move(api,str(i),'debit',20).status_code,range(10)))
    assert codes.count(200)==5
    assert codes.count(409)==5
    client,cid,_=api
    assert client.get(f'/clients/{cid}/balance').json()['balance']==0


def test_auth(api):
    client,cid,_=api
    assert client.get(f'/clients/{cid}/balance',headers={'X-API-Key':'wrong'}).status_code==401


def test_consolidated(api):
    client,cid,_=api
    aid=client.post('/accounts',json={'client_id':cid}).json()['id']
    assert move(api,'a','credit',100).status_code==200
    assert move((client,cid,aid),'b','credit',200).status_code==200
    assert client.get(f'/clients/{cid}/balance').json()['balance']==300
