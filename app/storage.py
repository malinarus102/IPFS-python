import os
import psycopg
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://ipfs:ipfs_password@localhost:5432/ipfs_db"
)
def save(kind, cid, data):
    if kind not in ("blocks", "manifests"):
        raise ValueError("Неизвестный тип данных")
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {kind} (cid, data)
                VALUES (%s, %s)
                ON CONFLICT (cid)
                DO UPDATE SET data = EXCLUDED.data
                """,
                (cid, data)
            )
def load(kind, cid):
    if kind not in ("blocks", "manifests"):
        raise ValueError("Неизвестный тип данных")
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT data FROM {kind} WHERE cid = %s",
                (cid,)
            )
            result = cur.fetchone()
    if result is None:
        return None
    return bytes(result[0])
