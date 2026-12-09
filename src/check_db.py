from src.db import get_connection

with get_connection() as conn:
    rows = conn.execute("SELECT location_id, name FROM locations ORDER BY 1").fetchall()
    print(len(rows), "địa điểm:", rows)