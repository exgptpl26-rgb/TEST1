"""
FastAPI Web API - Quản lý vi phạm doanh nghiệp
Cài đặt: pip install fastapi uvicorn psycopg2-binary pydantic
Chạy: uvicorn api:app --reload --host 0.0.0.0 --port 8000
"""

import os
from datetime import datetime
from typing import Optional

import psycopg2
import psycopg2.extras
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config.env_paths import load_database_env

load_database_env()

app = FastAPI(title="Business Violation API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Config ---
# PHASE TAG: Phase 0 - "Ban do tong quan"
# API bootstrap + Supabase/Postgres connection strategy.
# Dùng connection string từ Supabase:
#   DB_URL=postgresql://postgres:YOUR_PASSWORD@db.xxxxx.supabase.co:5432/postgres
# Hoặc cấu hình từng trường:
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "dbname": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}


def get_db():
    # PHASE TAG: Phase 0 fallback rule
    # Primary: DB_URL (direct Supabase URL)
    # Fallback: DB_CONFIG (config/database.env field mode)
    db_url = os.getenv("DB_URL")
    if db_url:
        return psycopg2.connect(db_url)
    return psycopg2.connect(**DB_CONFIG)


# --- Pydantic Models ---
# PHASE TAG: Phase 2 - "Phieu tiep nhan dau vao"
# Canonical request payloads before business processing.
class CompanyCreate(BaseModel):
    ma_so_dn: str
    ten_dn: str
    dia_chi: Optional[str] = None
    linh_vuc: Optional[str] = None
    ghi_chu: Optional[str] = None


class CompanyUpdate(BaseModel):
    ten_dn: Optional[str] = None
    dia_chi: Optional[str] = None
    linh_vuc: Optional[str] = None
    ghi_chu: Optional[str] = None


class ViolationCreate(BaseModel):
    company_id: int
    ma_vi_pham: Optional[str] = None
    tieu_de: str
    mo_ta: Optional[str] = None
    muc_do: str = "medium"
    trang_thai: str = "open"
    ngay_vi_pham: Optional[datetime] = None
    nguon: str = "manual"


class ViolationUpdate(BaseModel):
    tieu_de: Optional[str] = None
    mo_ta: Optional[str] = None
    muc_do: Optional[str] = None
    trang_thai: Optional[str] = None
    ngay_giai_quyet: Optional[datetime] = None


# PHASE TAG: Phase 1 - "Bia ho so + Noi dung ho so"
# Company identity/profile mirror from portal source of truth.
# ============ COMPANIES ============


@app.post("/api/companies")
def create_company(data: CompanyCreate):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO companies (ma_so_dn, ten_dn, dia_chi, linh_vuc, ghi_chu)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (data.ma_so_dn, data.ten_dn, data.dia_chi, data.linh_vuc, data.ghi_chu),
        )
        company_id = cur.fetchone()[0]
        conn.commit()
        return {"id": company_id, "message": "Company created"}
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(400, "Mã số doanh nghiệp đã tồn tại")
    finally:
        conn.close()


@app.get("/api/companies")
def list_companies(search: Optional[str] = Query(None)):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        if search:
            cur.execute(
                """SELECT c.*, COUNT(v.id) as violation_count,
                          SUM(CASE WHEN v.trang_thai = 'open' THEN 1 ELSE 0 END) as open_violations
                   FROM companies c
                   LEFT JOIN violations v ON c.id = v.company_id
                   WHERE c.ten_dn ILIKE %s OR c.ma_so_dn ILIKE %s
                   GROUP BY c.id ORDER BY c.ten_dn""",
                (f"%{search}%", f"%{search}%"),
            )
        else:
            cur.execute("""SELECT c.*, COUNT(v.id) as violation_count,
                          SUM(CASE WHEN v.trang_thai = 'open' THEN 1 ELSE 0 END) as open_violations
                   FROM companies c
                   LEFT JOIN violations v ON c.id = v.company_id
                   GROUP BY c.id ORDER BY c.ten_dn""")
        return cur.fetchall()
    finally:
        conn.close()


@app.get("/api/companies/{company_id}")
def get_company(company_id: int):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            """SELECT c.*, COUNT(v.id) as violation_count,
                      SUM(CASE WHEN v.trang_thai = 'open' THEN 1 ELSE 0 END) as open_violations
               FROM companies c
               LEFT JOIN violations v ON c.id = v.company_id
               WHERE c.id = %s GROUP BY c.id""",
            (company_id,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Doanh nghiệp không tồn tại")
        return row
    finally:
        conn.close()


@app.put("/api/companies/{company_id}")
def update_company(company_id: int, data: CompanyUpdate):
    conn = get_db()
    try:
        cur = conn.cursor()
        fields = []
        values = []
        for field, value in data.dict(exclude_unset=True).items():
            fields.append(f"{field} = %s")
            values.append(value)
        if not fields:
            return {"message": "No changes"}
        values.append(company_id)
        cur.execute(
            f"UPDATE companies SET {', '.join(fields)} WHERE id = %s",
            values,
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Doanh nghiệp không tồn tại")
        conn.commit()
        return {"message": "Updated"}
    finally:
        conn.close()


@app.delete("/api/companies/{company_id}")
def delete_company(company_id: int):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM companies WHERE id = %s", (company_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Doanh nghiệp không tồn tại")
        conn.commit()
        return {"message": "Deleted"}
    finally:
        conn.close()


# PHASE TAG: Phase 3/4 - "Cua so tra cuu portal" + "Ban quan tri nghiep vu"
# Violation intake/query/update APIs used by lookup/review flows.
# ============ VIOLATIONS ============


@app.post("/api/violations")
def create_violation(data: ViolationCreate):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO violations
               (company_id, ma_vi_pham, tieu_de, mo_ta, muc_do, trang_thai, ngay_vi_pham, nguon)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (
                data.company_id,
                data.ma_vi_pham,
                data.tieu_de,
                data.mo_ta,
                data.muc_do,
                data.trang_thai,
                data.ngay_vi_pham or datetime.now(),
                data.nguon,
            ),
        )
        violation_id = cur.fetchone()[0]
        conn.commit()
        return {"id": violation_id, "message": "Violation created"}
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(400, "Company ID không tồn tại")
    finally:
        conn.close()


@app.get("/api/violations")
def list_violations(
    company_id: Optional[int] = Query(None),
    muc_do: Optional[str] = Query(None),
    trang_thai: Optional[str] = Query(None),
    nguon: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        where = []
        params = []

        if company_id:
            where.append("v.company_id = %s")
            params.append(company_id)
        if muc_do:
            where.append("v.muc_do = %s")
            params.append(muc_do)
        if trang_thai:
            where.append("v.trang_thai = %s")
            params.append(trang_thai)
        if nguon:
            where.append("v.nguon = %s")
            params.append(nguon)

        where_clause = "WHERE " + " AND ".join(where) if where else ""

        cur.execute(
            f"""SELECT v.*, c.ten_dn, c.ma_so_dn
                FROM violations v
                JOIN companies c ON v.company_id = c.id
                {where_clause}
                ORDER BY v.ngay_vi_pham DESC
                LIMIT %s OFFSET %s""",
            params + [limit, offset],
        )
        return cur.fetchall()
    finally:
        conn.close()


@app.get("/api/violations/{violation_id}")
def get_violation(violation_id: int):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            """SELECT v.*, c.ten_dn, c.ma_so_dn
               FROM violations v
               JOIN companies c ON v.company_id = c.id
               WHERE v.id = %s""",
            (violation_id,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Vi phạm không tồn tại")
        return row
    finally:
        conn.close()


@app.put("/api/violations/{violation_id}")
def update_violation(violation_id: int, data: ViolationUpdate):
    conn = get_db()
    try:
        cur = conn.cursor()
        fields = []
        values = []
        for field, value in data.dict(exclude_unset=True).items():
            db_field = {
                "tieu_de": "tieu_de",
                "mo_ta": "mo_ta",
                "muc_do": "muc_do",
                "trang_thai": "trang_thai",
                "ngay_giai_quyet": "ngay_giai_quyet",
            }.get(field)
            if db_field:
                fields.append(f"{db_field} = %s")
                values.append(value)
        if not fields:
            return {"message": "No changes"}
        values.append(violation_id)
        cur.execute(
            f"UPDATE violations SET {', '.join(fields)} WHERE id = %s",
            values,
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Vi phạm không tồn tại")
        conn.commit()
        return {"message": "Updated"}
    finally:
        conn.close()


@app.delete("/api/violations/{violation_id}")
def delete_violation(violation_id: int):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM violations WHERE id = %s", (violation_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Vi phạm không tồn tại")
        conn.commit()
        return {"message": "Deleted"}
    finally:
        conn.close()


# PHASE TAG: Phase 6 - "Phong dieu hanh" (trace log)
# ============ AUDIT LOGS ============


@app.get("/api/violations/{violation_id}/logs")
def get_violation_logs(violation_id: int):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            """SELECT * FROM audit_logs
               WHERE table_name = 'violations' AND record_id = %s
               ORDER BY changed_at DESC""",
            (violation_id,),
        )
        return cur.fetchall()
    finally:
        conn.close()


# PHASE TAG: Phase 6 - "Phong dieu hanh" (checkpoint + fallback support)
# ============ CHECKPOINTS ============


@app.post("/api/checkpoints/{company_id}")
def create_checkpoint(company_id: int):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT create_checkpoint(%s)", (company_id,))
        checkpoint_id = cur.fetchone()[0]
        conn.commit()
        return {"checkpoint_id": checkpoint_id, "message": "Checkpoint created"}
    finally:
        conn.close()


@app.post("/api/checkpoints/all")
def create_all_checkpoints():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies")
        companies = cur.fetchall()
        for (cid,) in companies:
            cur.execute("SELECT create_checkpoint(%s)", (cid,))
        conn.commit()
        return {"message": f"Checkpoints created for {len(companies)} companies"}
    finally:
        conn.close()


@app.get("/api/checkpoints/{company_id}/list")
def list_checkpoints(company_id: int):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            """SELECT id, violation_count, created_at
               FROM checkpoints WHERE company_id = %s
               ORDER BY created_at DESC LIMIT 20""",
            (company_id,),
        )
        return cur.fetchall()
    finally:
        conn.close()


@app.get("/api/checkpoints/{checkpoint_id}/compare")
def compare_checkpoint(checkpoint_id: int):
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM compare_checkpoint(%s)", (checkpoint_id,))
        return cur.fetchall()
    finally:
        conn.close()


# PHASE TAG: Phase 6 - "Phong dieu hanh" (dashboard/operational metrics)
# ============ STATS ============


@app.get("/api/stats/overview")
def stats_overview():
    conn = get_db()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT
                COUNT(DISTINCT c.id) AS total_companies,
                COUNT(v.id) AS total_violations,
                COUNT(v.id) FILTER (WHERE v.trang_thai = 'open') AS open_violations,
                COUNT(v.id) FILTER (WHERE v.muc_do = 'critical') AS critical_violations,
                MAX(v.ngay_vi_pham) AS latest_violation
            FROM companies c
            LEFT JOIN violations v ON c.id = v.company_id
        """)
        return cur.fetchone()
    finally:
        conn.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
