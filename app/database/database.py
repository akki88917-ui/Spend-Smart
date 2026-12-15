import os
import sqlite3
import psycopg2
from psycopg2.extras import RealDictCursor

def get_db():
    url = os.environ.get("DATABASE_URL")
    if url:
        return psycopg2.connect(url, cursor_factory=RealDictCursor)
    conn = sqlite3.connect("agriassist.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    is_postgres = os.environ.get("DATABASE_URL") is not None
    
    if is_postgres:
        cur.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS scans (id SERIAL PRIMARY KEY, user_id INTEGER, type TEXT, label TEXT, amount NUMERIC, date TEXT)")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, password TEXT)")
        cur.execute("CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, type TEXT, label TEXT, amount NUMERIC, date TEXT)")
    
    conn.commit()
    cur.close()
    conn.close()
