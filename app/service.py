from datetime import datetime, timezone
from uuid import uuid4
from fastapi import HTTPException
from app.db import connection

LIMIT = 10**15


def create_client(name):
    client_id = str(uuid4())
    with connection(True) as db:
        db.execute('INSERT INTO clients VALUES (?,?)', (client_id,name))
    return {'id':client_id,'name':name}


def create_account(client_id):
    account_id = str(uuid4())
    with connection(True) as db:
        if not db.execute('SELECT 1 FROM clients WHERE id=?',(client_id,)).fetchone():
            raise HTTPException(404,'Cliente inexistente')
        db.execute('INSERT INTO accounts(id,client_id) VALUES (?,?)',(account_id,client_id))
    return {'id':account_id,'client_id':client_id,'balance':0}


def move(account_id, key, kind, amount):
    with connection(True) as db:
        account = db.execute('SELECT * FROM accounts WHERE id=?',(account_id,)).fetchone()
        if not account:
            raise HTTPException(404,'Conta inexistente')
        old = db.execute('SELECT * FROM movements WHERE account_id=? AND request_key=?',(account_id,key)).fetchone()
        if old:
            if old['kind'] != kind or old['amount'] != amount:
                raise HTTPException(409,'Chave reutilizada com dados diferentes')
            return dict(old)
        balance = account['balance'] + (amount if kind=='credit' else -amount)
        if not 0 <= balance <= LIMIT:
            raise HTTPException(409,'Saldo insuficiente ou limite excedido')
        movement = (str(uuid4()),account_id,key,kind,amount,datetime.now(timezone.utc).isoformat(timespec='microseconds'),balance)
        db.execute('INSERT INTO movements VALUES (?,?,?,?,?,?,?)',movement)
        db.execute('UPDATE accounts SET balance=? WHERE id=?',(balance,account_id))
        return dict(db.execute('SELECT * FROM movements WHERE id=?',(movement[0],)).fetchone())


def balance(client_id, at=None):
    with connection() as db:
        db.execute('BEGIN')
        if not db.execute('SELECT 1 FROM clients WHERE id=?',(client_id,)).fetchone():
            raise HTTPException(404,'Cliente inexistente')
        if at is None:
            total = sum(r[0] for r in db.execute('SELECT balance FROM accounts WHERE client_id=?',(client_id,)))
        else:
            total = sum(r[0] if r[1]=='credit' else -r[0] for r in db.execute('SELECT m.amount,m.kind FROM movements m JOIN accounts a ON a.id=m.account_id WHERE a.client_id=? AND m.created_at<=?',(client_id,at)))
        return {'client_id':client_id,'balance':total,'at':at}


def statement(account_id, limit, offset):
    with connection() as db:
        db.execute('BEGIN')
        if not db.execute('SELECT 1 FROM accounts WHERE id=?',(account_id,)).fetchone():
            raise HTTPException(404,'Conta inexistente')
        return [dict(r) for r in db.execute('SELECT * FROM movements WHERE account_id=? ORDER BY created_at DESC,id DESC LIMIT ? OFFSET ?',(account_id,limit,offset))]
