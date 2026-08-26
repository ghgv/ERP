from contextlib import asynccontextmanager
from datetime import datetime
import sqlite3

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from io import BytesIO

from fastapi.responses import StreamingResponse

from openpyxl import Workbook
from openpyxl.styles import Font

from openpyxl.styles import PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.styles import PatternFill

from datetime import datetime


DB = "crm.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.executescript("""
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        pais TEXT
    );

    CREATE TABLE IF NOT EXISTS issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        client_id INTEGER NOT NULL,

        titulo TEXT NOT NULL,
        estatus TEXT NOT NULL DEFAULT 'Abierto',
        criticidad TEXT NOT NULL DEFAULT 'Media',

        fecha_actualizacion TEXT,

        pre_sales TEXT,
        project_manager TEXT,
        marca TEXT,
        am_fabricante TEXT,
        peer_cliente TEXT,

        created_at TEXT NOT NULL,

        FOREIGN KEY(client_id)
            REFERENCES clients(id)
    );

    CREATE TABLE IF NOT EXISTS updates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        issue_id INTEGER NOT NULL,

        fecha TEXT NOT NULL,
        comentario TEXT NOT NULL,
        autor TEXT,

        created_at TEXT NOT NULL,

        FOREIGN KEY(issue_id)
            REFERENCES issues(id)
            ON DELETE CASCADE
    );
    """)

    conn.commit()
    conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Mini CRM",
    lifespan=lifespan
)


# --------------------------------------------------
# MODELOS
# --------------------------------------------------

class ClientCreate(BaseModel):
    nombre: str
    pais: str | None = None


class IssueCreate(BaseModel):
    client_id: int
    titulo: str

    estatus: str = "Abierto"
    criticidad: str = "Media"

    pre_sales: str | None = None
    project_manager: str | None = None
    marca: str | None = None
    am_fabricante: str | None = None
    peer_cliente: str | None = None


class IssueUpdate(BaseModel):
    titulo: str
    estatus: str
    criticidad: str

    pre_sales: str | None = None
    project_manager: str | None = None
    marca: str | None = None
    am_fabricante: str | None = None
    peer_cliente: str | None = None


class UpdateCreate(BaseModel):
    comentario: str
    autor: str | None = None


class IssueUpdate(BaseModel):

    client_id: int

    estatus: str

    criticidad: str

    marca: str | None = None

    pre_sales: str | None = None

    project_manager: str | None = None

    am_fabricante: str | None = None

    peer_cliente: str | None = None

# --------------------------------------------------
# CLIENTES
# --------------------------------------------------

@app.get("/api/clients")
def list_clients():

    conn = get_db()

    rows = conn.execute("""
    SELECT *
    FROM clients
    ORDER BY
        pais,
        nombre
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


@app.post("/api/clients")
def create_client(client: ClientCreate):

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO clients (
            nombre,
            pais
        )
        VALUES (?, ?)
    """, (
        client.nombre,
        client.pais
    ))

    conn.commit()

    client_id = cursor.lastrowid

    conn.close()

    return {
        "id": client_id,
        **client.model_dump()
    }



# --------------------------------------------------
# ISSUES
# --------------------------------------------------

@app.get("/api/issues")
def list_issues(
    status: str | None = None,
    criticidad: str | None = None,
    marca: str | None = None,
    client_id: int | None = None
):

    conn = get_db()

    query = """
        SELECT
            i.*,
            c.nombre AS cliente,
            c.pais
        FROM issues i
        JOIN clients c
            ON c.id = i.client_id
        WHERE 1=1
    """

    params = []

    if status:
        query += " AND i.estatus = ?"
        params.append(status)

    if criticidad:
        query += " AND i.criticidad = ?"
        params.append(criticidad)

    if marca:
        query += " AND i.marca = ?"
        params.append(marca)

    if client_id:
        query += " AND i.client_id = ?"
        params.append(client_id)

    query += """
        ORDER BY
            CASE i.criticidad
                WHEN 'Alta' THEN 1
                WHEN 'Media' THEN 2
                WHEN 'Baja' THEN 3
                ELSE 4
            END,
            i.fecha_actualizacion DESC
    """

    rows = conn.execute(
        query,
        params
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


@app.get("/api/issues/{issue_id}")
def get_issue(issue_id: int):

    conn = get_db()

    issue = conn.execute("""
        SELECT
            i.*,
            c.nombre AS cliente,
            c.pais
        FROM issues i
        JOIN clients c
            ON c.id = i.client_id
        WHERE i.id = ?
    """, (issue_id,)).fetchone()

    if not issue:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="Issue no encontrado"
        )

    updates = conn.execute("""
        SELECT *
        FROM updates
        WHERE issue_id = ?
        ORDER BY fecha DESC, id DESC
    """, (issue_id,)).fetchall()

    conn.close()

    result = dict(issue)

    result["updates"] = [
        dict(row)
        for row in updates
    ]

    return result


@app.post("/api/issues")
def create_issue(issue: IssueCreate):

    conn = get_db()

    client = conn.execute("""
        SELECT id
        FROM clients
        WHERE id = ?
    """, (issue.client_id,)).fetchone()

    if not client:
        conn.close()

        raise HTTPException(
            status_code=404,
            detail="Cliente no encontrado"
        )

    now = datetime.now().isoformat(
        timespec="seconds"
    )

    cursor = conn.execute("""
        INSERT INTO issues (
            client_id,
            titulo,
            estatus,
            criticidad,
            fecha_actualizacion,
            pre_sales,
            project_manager,
            marca,
            am_fabricante,
            peer_cliente,
            created_at
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
    """, (
        issue.client_id,
        issue.titulo,
        issue.estatus,
        issue.criticidad,
        now,
        issue.pre_sales,
        issue.project_manager,
        issue.marca,
        issue.am_fabricante,
        issue.peer_cliente,
        now
    ))

    conn.commit()

    issue_id = cursor.lastrowid

    conn.close()

    return {
        "id": issue_id
    }


@app.put("/api/issues/{issue_id}")

def update_issue(
    issue_id: int,
    issue: IssueUpdate
):

    conn = get_db()

    conn.execute("""
        UPDATE issues
        SET
            client_id=?,
            estatus=?,
            criticidad=?,
            marca=?,
            pre_sales=?,
            project_manager=?,
            am_fabricante=?,
            peer_cliente=?
        WHERE id=?
    """, (

        issue.client_id,

        issue.estatus,

        issue.criticidad,

        issue.marca,

        issue.pre_sales,

        issue.project_manager,

        issue.am_fabricante,

        issue.peer_cliente,

        issue_id

    ))

    conn.commit()

    conn.close()

    return {
        "success": True
    }


@app.delete("/api/issues/{issue_id}")
def delete_issue(issue_id: int):

    conn = get_db()

    conn.execute(
        "DELETE FROM updates WHERE issue_id = ?",
        (issue_id,)
    )

    cursor = conn.execute(
        "DELETE FROM issues WHERE id = ?",
        (issue_id,)
    )

    conn.commit()

    if cursor.rowcount == 0:
        conn.close()

        raise HTTPException(
            status_code=404,
            detail="Issue no encontrado"
        )

    conn.close()

    return {
        "ok": True
    }


# --------------------------------------------------
# UPDATES
# --------------------------------------------------

@app.post("/api/issues/{issue_id}/updates")
def add_update(
    issue_id: int,
    update: UpdateCreate
):

    conn = get_db()

    issue = conn.execute("""
        SELECT id
        FROM issues
        WHERE id = ?
    """, (issue_id,)).fetchone()

    if not issue:
        conn.close()

        raise HTTPException(
            status_code=404,
            detail="Issue no encontrado"
        )

    now = datetime.now().isoformat(
        timespec="seconds"
    )

    cursor = conn.execute("""
        INSERT INTO updates (
            issue_id,
            fecha,
            comentario,
            autor,
            created_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        issue_id,
        now,
        update.comentario,
        update.autor,
        now
    ))

    conn.execute("""
        UPDATE issues
        SET fecha_actualizacion = ?
        WHERE id = ?
    """, (
        now,
        issue_id
    ))

    conn.commit()

    update_id = cursor.lastrowid

    conn.close()

    return {
        "id": update_id
    }


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.get("/api/dashboard")
def dashboard():

    conn = get_db()

    abiertos = conn.execute("""
        SELECT COUNT(*) AS total
        FROM issues
        WHERE estatus = 'Abierto'
    """).fetchone()["total"]

    alta = conn.execute("""
        SELECT COUNT(*) AS total
        FROM issues
        WHERE estatus = 'Abierto'
          AND criticidad = 'Alta'
    """).fetchone()["total"]

    cerrados = conn.execute("""
        SELECT COUNT(*) AS total
        FROM issues
        WHERE estatus = 'Cerrado'
    """).fetchone()["total"]

    clientes = conn.execute("""
        SELECT COUNT(*) AS total
        FROM clients
    """).fetchone()["total"]

    conn.close()

    return {
        "abiertos": abiertos,
        "alta": alta,
        "cerrados": cerrados,
        "clientes": clientes
    }

@app.get("/api/export/issues")
def export_issues():

    conn = get_db()

    # =====================================================
    # ISSUES
    # =====================================================

    issues = conn.execute("""

    SELECT

        i.id,

        c.nombre,
        c.pais,

        i.titulo,
        i.estatus,
        i.criticidad,
        i.fecha_actualizacion,

        i.pre_sales,
        i.project_manager,
        i.marca,
        i.am_fabricante,
        i.peer_cliente,

        GROUP_CONCAT(
            CASE
                WHEN u.comentario IS NOT NULL
                THEN
                    COALESCE(u.fecha, '') ||
                    CASE
                        WHEN u.autor IS NOT NULL
                        THEN ' - ' || u.autor
                        ELSE ''
                    END ||
                    ' - ' || u.comentario
            END,
            CHAR(10)
        ) AS historial

    FROM issues i

    JOIN clients c
        ON c.id = i.client_id

    LEFT JOIN updates u
        ON u.issue_id = i.id

    GROUP BY i.id

    ORDER BY
        c.pais,
        c.nombre,
        i.titulo

    """).fetchall()

    # =====================================================
    # HISTORIAL
    # =====================================================

    history = conn.execute("""

        SELECT

            c.nombre,
            c.pais,

            i.titulo,

            u.fecha,
            u.autor,
            u.comentario

        FROM updates u

        JOIN issues i
            ON i.id=u.issue_id

        JOIN clients c
            ON c.id=i.client_id

        ORDER BY

            c.pais,
            c.nombre,
            i.titulo,
            u.fecha

    """).fetchall()

    conn.close()

    # =====================================================
    # EXCEL
    # =====================================================

    wb = Workbook()

    # =====================================================
    # HOJA ISSUES
    # =====================================================

    ws = wb.active

    ws.title = "Issues"

    headers = [

        "Cliente",
        "País",
        "Issue",
        "Estado",
        "Criticidad",
        "Actualización",
        "Pre-sales",
        "Project Manager",
        "Marca",
        "AM Fabricante",
        "Peer Cliente"

    ]

    ws.append(headers)

    blue = PatternFill(
        "solid",
        fgColor="1F4E78"
    )

    for cell in ws[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = blue

        cell.alignment = Alignment(
            horizontal="center"
        )

    ws.freeze_panes = "A2"

    ws.auto_filter.ref = "A1:K1"

    for row in issues:

        ws.append([

            row["nombre"],
            row["pais"],
            row["titulo"],
            row["estatus"],
            row["criticidad"],
            row["historial"] or "",
            row["pre_sales"],
            row["project_manager"],
            row["marca"],
            row["am_fabricante"],
            row["peer_cliente"]

        ])
    for row in ws.iter_rows(min_row=2):

        row[5].alignment = Alignment(
            wrap_text=True,
            vertical="top"
        )

    green = PatternFill(
        "solid",
        fgColor="C6EFCE"
    )

    red = PatternFill(
        "solid",
        fgColor="FFC7CE"
    )

    yellow = PatternFill(
        "solid",
        fgColor="FFEB9C"
    )

    for r in range(2, ws.max_row + 1):

        estado = ws[f"D{r}"].value

        if estado == "Abierto":
            ws[f"D{r}"].fill = yellow
        else:
            ws[f"D{r}"].fill = green

        criticidad = ws[f"E{r}"].value

        if criticidad == "Alta":
            ws[f"E{r}"].fill = red

        elif criticidad == "Media":
            ws[f"E{r}"].fill = yellow

        else:
            ws[f"E{r}"].fill = green

    for col in range(1, ws.max_column + 1):

        letter = get_column_letter(col)

        max_len = 0

        for cell in ws[letter]:

            if cell.value:

                max_len = max(
                    max_len,
                    len(str(cell.value))
                )

        ws.column_dimensions[
            letter
        ].width = min(max_len + 4, 40)

    # =====================================================
    # HOJA HISTORIAL
    # =====================================================

    ws2 = wb.create_sheet("Historial")

    ws2.append([

        "Cliente",
        "País",
        "Issue",
        "Fecha",
        "Autor",
        "Comentario"

    ])

    for cell in ws2[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = blue

        cell.alignment = Alignment(
            horizontal="center"
        )

    ws2.freeze_panes = "A2"

    ws2.auto_filter.ref = "A1:F1"

    for row in history:

        ws2.append([

            row["nombre"],
            row["pais"],
            row["titulo"],
            row["fecha"],
            row["autor"],
            row["comentario"]

        ])

    for row in ws2.iter_rows(min_row=2):

        row[5].alignment = Alignment(
            wrap_text=True,
            vertical="top"
        )

    for col in range(1, ws2.max_column + 1):

        letter = get_column_letter(col)

        max_len = 0

        for cell in ws2[letter]:

            if cell.value:

                max_len = max(
                    max_len,
                    len(str(cell.value))
                )

        if letter == "F":

            ws2.column_dimensions[
                letter
            ].width = 100

        else:

            ws2.column_dimensions[
                letter
            ].width = min(max_len + 4, 40)

    # =====================================================
    # DESCARGA
    # =====================================================

    stream = BytesIO()

    wb.save(stream)

    stream.seek(0)

    fecha = datetime.now().strftime("%Y-%m-%d")

    filename = f"CRM_Issues_{fecha}.xlsx"

    return StreamingResponse(
    stream,

    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

    headers={
        "Content-Disposition":
            f'attachment; filename="{filename}"'
    }
)

# --------------------------------------------------
# FRONTEND
# --------------------------------------------------

app.mount(
    "/",
    StaticFiles(
        directory="static",
        html=True
    ),
    name="static"
)