import os
import sqlite3
from contextlib import contextmanager

@contextmanager
def connection(write=False):
    db = sqlite3.connect(os.getenv('BANK_DB', 'bank.db'), timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA foreign_keys=ON')
        if write:
            db.execute('BEGIN IMMEDIATE')
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize():
    with connection() as db:
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript('''
        CREATE TABLE IF NOT EXISTS clients(id TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), balance INTEGER NOT NULL DEFAULT 0 CHECK(balance >= 0));
        CREATE TABLE IF NOT EXISTS movements(id TEXT PRIMARY KEY, account_id TEXT NOT NULL REFERENCES accounts(id), request_key TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('credit','debit')), amount INTEGER NOT NULL CHECK(amount > 0), created_at TEXT NOT NULL, balance_after INTEGER NOT NULL CHECK(balance_after >= 0), UNIQUE(account_id,request_key));
        CREATE INDEX IF NOT EXISTS idx_movements ON movements(account_id,created_at,id);
        CREATE INDEX IF NOT EXISTS idx_accounts ON accounts(client_id);
        ''')
