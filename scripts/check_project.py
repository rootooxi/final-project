import asyncio
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import uuid

import asyncpg
import httpx

sys.path.insert(0, str(Path.cwd()))
from app.config import settings

database = "qa_" + uuid.uuid4().hex
connection = dict(host=settings.POSTGRES_HOST, port=settings.POSTGRES_PORT,
                  user=settings.POSTGRES_USER, password=settings.POSTGRES_PASSWORD,
                  database=settings.POSTGRES_DB)


async def database_action(create):
    conn = await asyncpg.connect(**connection)
    try:
        if create:
            await conn.execute(f'CREATE DATABASE "{database}"')
        else:
            await conn.execute(f'DROP DATABASE "{database}" WITH (FORCE)')
    finally:
        await conn.close()


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait(url):
    with httpx.Client(timeout=1, trust_env=False) as client:
        for _ in range(100):
            try:
                if client.get(url).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(.1)
    raise RuntimeError("Server did not start")


api_port, cal_port = port(), port()
env = dict(os.environ, POSTGRES_DB=database, POSTGRES_HOST=connection["host"],
           BASE_URL=f"http://127.0.0.1:{api_port}/api/v1",
           CALENDAR_BASE_URL=f"http://127.0.0.1:{cal_port}",
           CALENDAR_STUB_URL=f"http://127.0.0.1:{cal_port}",
           DEMO_ALICE_PASSWORD="alice-secret", DEMO_BOB_PASSWORD="bob-secret",
           DEMO_ADMIN_PASSWORD="admin-secret", NO_PROXY="127.0.0.1,localhost",
           PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
processes = []
asyncio.run(database_action(True))
try:
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True)
    subprocess.run([sys.executable, "-m", "app.seed"], env=env, check=True)
    subprocess.run([sys.executable, "-m", "app.seed"], env=env, check=True)
    for app, p in [("stub_calendar.main:app", cal_port), ("app.main:app", api_port)]:
        processes.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", app, "--host", "127.0.0.1",
             "--port", str(p), "--log-level", "warning"], env=env))
    wait(f"http://127.0.0.1:{cal_port}/20261221")
    wait(env["BASE_URL"] + "/health")
    result = subprocess.run([sys.executable, "-m", "pytest", *(sys.argv[1:] or ["tests"]),
                             "-q", "--tb=short"], env=env)
    sys.exit(result.returncode)
finally:
    for process in processes:
        process.terminate()
        process.wait()
    asyncio.run(database_action(False))
