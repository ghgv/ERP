from quotation_export import generar_excel_cotizacion

from fastapi import (
    FastAPI,
    Form,
    File,
    UploadFile,
    HTTPException,
)

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel, Field
from typing import List, Optional

from fastapi.responses import StreamingResponse

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, PieChart, Reference

from io import BytesIO
from collections import defaultdict

from pathlib import Path
from datetime import datetime

import sqlite3
import shutil
import uuid


# ============================================================
# CONFIGURACIÓN
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "po.db"

UPLOAD_DIR = BASE_DIR / "uploads"

STATIC_DIR = BASE_DIR / "static"


UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)


app = FastAPI(
    title="Purchase Order Manager",
    version="3.0",
)


# ============================================================
# DATABASE
# ============================================================

def get_db():

    conn = sqlite3.connect(
        DB_PATH
    )

    conn.row_factory = sqlite3.Row

    conn.execute(
        "PRAGMA foreign_keys = ON"
    )

    return conn


# ============================================================
# VERIFICAR SI EXISTE UNA TABLA
# ============================================================

def tabla_existe(
    conn,
    tabla
):

    row = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name = ?
        """,
        (tabla,)
    ).fetchone()

    return row is not None


# ============================================================
# VERIFICAR SI EXISTE UNA COLUMNA
# ============================================================

def columna_existe(
    conn,
    tabla,
    columna
):

    columnas = conn.execute(
        f"""
        PRAGMA table_info({tabla})
        """
    ).fetchall()

    return any(
        row["name"] == columna
        for row in columnas
    )


# ============================================================
# AGREGAR COLUMNA SIN DESTRUIR DATOS
# ============================================================

def agregar_columna_si_falta(
    conn,
    tabla,
    columna,
    definicion
):

    if columna_existe(
        conn,
        tabla,
        columna
    ):

        return False


    conn.execute(
        f"""
        ALTER TABLE {tabla}
        ADD COLUMN {columna} {definicion}
        """
    )


    print(
        f"[DB] Columna agregada: "
        f"{tabla}.{columna}"
    )

    return True


# ============================================================
# INICIALIZAR / MIGRAR DATABASE
# ============================================================

def init_db():

    conn = get_db()

    try:

        # ====================================================
        # CLIENTES
        #
        # CREATE TABLE IF NOT EXISTS:
        # si la tabla existe NO se toca.
        # ====================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clients (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                nombre TEXT NOT NULL,

                razon_social TEXT,

                identificacion_fiscal TEXT,

                pais TEXT,

                impuesto_nombre TEXT
                    NOT NULL DEFAULT 'IVA',

                impuesto_porcentaje REAL
                    NOT NULL DEFAULT 0,

                moneda TEXT
                    NOT NULL DEFAULT 'USD',

                activo INTEGER
                    NOT NULL DEFAULT 1,

                fecha_creacion TEXT NOT NULL,

                fecha_actualizacion TEXT NOT NULL
            )
            """
        )


        # ====================================================
        # PURCHASE ORDERS
        #
        # Esta definición se usa solamente si purchase_orders
        # todavía NO existe.
        #
        # Si ya existe, SQLite no la recrea.
        # ====================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS purchase_orders (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                cliente TEXT NOT NULL,

                cliente_id INTEGER,

                gpmid TEXT NOT NULL,

                po_cliente TEXT,

                asunto TEXT,

                valor_po REAL
                    NOT NULL DEFAULT 0,

                gp_porcentaje REAL
                    NOT NULL DEFAULT 0,

                moneda TEXT
                    NOT NULL DEFAULT 'USD',

                fecha TEXT,

                fabricante TEXT,

                pm TEXT,

                estatus TEXT
                    NOT NULL DEFAULT 'Recibida',

                impuesto_nombre TEXT,

                impuesto_porcentaje REAL
                    NOT NULL DEFAULT 0,

                nombre_archivo TEXT,

                ruta_archivo TEXT,

                fecha_creacion TEXT NOT NULL,

                fecha_actualizacion TEXT NOT NULL,

                FOREIGN KEY(cliente_id)
                    REFERENCES clients(id)
            )
            """
        )


        # ====================================================
        # MIGRACIÓN SEGURA DE CLIENTS
        #
        # Solo agrega columnas faltantes.
        # NO borra.
        # NO renombra.
        # NO modifica registros.
        # ====================================================

        columnas_clients = {

            "razon_social":
                "TEXT",

            "identificacion_fiscal":
                "TEXT",

            "pais":
                "TEXT",

            "impuesto_nombre":
                "TEXT DEFAULT 'IVA'",

            "impuesto_porcentaje":
                "REAL DEFAULT 0",

            "moneda":
                "TEXT DEFAULT 'USD'",

            "activo":
                "INTEGER DEFAULT 1",

            "fecha_creacion":
                "TEXT",

            "fecha_actualizacion":
                "TEXT",
        }


        for (
            columna,
            definicion
        ) in columnas_clients.items():

            agregar_columna_si_falta(
                conn,
                "clients",
                columna,
                definicion
            )


        # ====================================================
        # MIGRACIÓN SEGURA DE PURCHASE ORDERS
        # ====================================================

        columnas_purchase_orders = {

            # Relación con cliente
            "cliente_id":
                "INTEGER",

            # Número de PO entregado por el cliente
            "po_cliente":
                "TEXT",

            # Descripción / asunto
            "asunto":
                "TEXT",

            # GP
            "gp_porcentaje":
                "REAL DEFAULT 0",

            # Moneda
            "moneda":
                "TEXT DEFAULT 'USD'",

            # Impuesto histórico de la PO
            "impuesto_nombre":
                "TEXT",

            "impuesto_porcentaje":
                "REAL DEFAULT 0",

            # Archivo
            "nombre_archivo":
                "TEXT",

            "ruta_archivo":
                "TEXT",

            # Auditoría
            "fecha_creacion":
                "TEXT",

            "fecha_actualizacion":
                "TEXT",
        }


        for (
            columna,
            definicion
        ) in columnas_purchase_orders.items():

            agregar_columna_si_falta(
                conn,
                "purchase_orders",
                columna,
                definicion
            )



        # ====================================================
        # COTIZADOR - NUEVAS TABLAS
        #
        # Todas son CREATE TABLE IF NOT EXISTS.
        # No se elimina ni recrea ninguna tabla anterior.
        # ====================================================

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS client_product_taxes (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                client_id INTEGER NOT NULL,

                product_type TEXT NOT NULL,

                tax_name TEXT NOT NULL DEFAULT '',

                tax_percentage REAL NOT NULL DEFAULT 0,

                fecha_creacion TEXT,

                fecha_actualizacion TEXT,

                FOREIGN KEY(client_id)
                    REFERENCES clients(id),

                UNIQUE(client_id, product_type)
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quotations (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                quotation_number TEXT NOT NULL,

                version INTEGER NOT NULL DEFAULT 1,

                client_id INTEGER NOT NULL,

                client_name TEXT NOT NULL,

                asunto TEXT,

                fecha TEXT NOT NULL,

                valida_hasta TEXT,

                moneda TEXT NOT NULL DEFAULT 'USD',

                estatus TEXT NOT NULL DEFAULT 'Borrador',

                iva_nombre TEXT NOT NULL DEFAULT 'IVA',

                iva_porcentaje REAL NOT NULL DEFAULT 0,

                subtotal_venta REAL NOT NULL DEFAULT 0,

                total_costo REAL NOT NULL DEFAULT 0,

                gross_profit REAL NOT NULL DEFAULT 0,

                gross_profit_percentage REAL NOT NULL DEFAULT 0,

                product_tax_total REAL NOT NULL DEFAULT 0,

                iva_total REAL NOT NULL DEFAULT 0,

                grand_total REAL NOT NULL DEFAULT 0,

                fecha_creacion TEXT NOT NULL,

                fecha_actualizacion TEXT NOT NULL,

                FOREIGN KEY(client_id)
                    REFERENCES clients(id),

                UNIQUE(quotation_number, version)
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quotation_items (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                quotation_id INTEGER NOT NULL,

                line_number INTEGER NOT NULL,

                sku TEXT NOT NULL,

                description TEXT,

                product_type TEXT NOT NULL,

                list_price REAL NOT NULL DEFAULT 0,

                discount_percentage REAL NOT NULL DEFAULT 0,

                quantity REAL NOT NULL DEFAULT 1,

                unit_cost REAL NOT NULL DEFAULT 0,

                total_cost REAL NOT NULL DEFAULT 0,

                gp_percentage REAL NOT NULL DEFAULT 0,

                unit_sale_price REAL NOT NULL DEFAULT 0,

                sale_total REAL NOT NULL DEFAULT 0,

                product_tax_name TEXT,

                product_tax_percentage REAL NOT NULL DEFAULT 0,

                product_tax_amount REAL NOT NULL DEFAULT 0,

                iva_name TEXT,

                iva_percentage REAL NOT NULL DEFAULT 0,

                iva_amount REAL NOT NULL DEFAULT 0,

                line_total REAL NOT NULL DEFAULT 0,

                FOREIGN KEY(quotation_id)
                    REFERENCES quotations(id)
                    ON DELETE CASCADE
            )
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
                idx_quotations_client
            ON quotations(client_id)
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
                idx_quotations_date
            ON quotations(fecha)
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
                idx_quotation_items_quote
            ON quotation_items(quotation_id)
            """
        )


        # ====================================================
        # COMPLETAR VALORES NULOS DE COLUMNAS NUEVAS
        #
        # No modifica datos comerciales anteriores.
        # Solamente da defaults donde una columna nueva quedó
        # NULL después del ALTER TABLE.
        # ====================================================

        conn.execute(
            """
            UPDATE purchase_orders
            SET gp_porcentaje = 0
            WHERE gp_porcentaje IS NULL
            """
        )


        conn.execute(
            """
            UPDATE purchase_orders
            SET impuesto_porcentaje = 0
            WHERE impuesto_porcentaje IS NULL
            """
        )


        conn.execute(
            """
            UPDATE purchase_orders
            SET moneda = 'USD'
            WHERE moneda IS NULL
               OR trim(moneda) = ''
            """
        )


        conn.execute(
            """
            UPDATE clients
            SET impuesto_nombre = 'IVA'
            WHERE impuesto_nombre IS NULL
               OR trim(impuesto_nombre) = ''
            """
        )


        conn.execute(
            """
            UPDATE clients
            SET impuesto_porcentaje = 0
            WHERE impuesto_porcentaje IS NULL
            """
        )


        conn.execute(
            """
            UPDATE clients
            SET moneda = 'USD'
            WHERE moneda IS NULL
               OR trim(moneda) = ''
            """
        )


        conn.execute(
            """
            UPDATE clients
            SET activo = 1
            WHERE activo IS NULL
            """
        )


        conn.commit()

        print(
            "[DB] Base de datos verificada correctamente."
        )


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


# ============================================================
# INICIALIZAR DB
# ============================================================

init_db()


# ============================================================
# UTILIDADES
# ============================================================

def ahora():

    return datetime.now().isoformat(
        timespec="seconds"
    )


# ============================================================
# OBTENER CLIENTE
# ============================================================

def obtener_cliente(
    cliente_id: int
):

    conn = get_db()

    try:

        cliente = conn.execute(
            """
            SELECT *
            FROM clients
            WHERE id = ?
            """,
            (cliente_id,)
        ).fetchone()


    finally:

        conn.close()


    if not cliente:

        raise HTTPException(
            status_code=404,
            detail="Cliente no encontrado"
        )


    return dict(cliente)


# ============================================================
# OBTENER PO
# ============================================================

def obtener_po(
    po_id: int
):

    conn = get_db()

    try:

        po = conn.execute(
            """
            SELECT *
            FROM purchase_orders
            WHERE id = ?
            """,
            (po_id,)
        ).fetchone()


    finally:

        conn.close()


    if not po:

        raise HTTPException(
            status_code=404,
            detail="Purchase Order no encontrada"
        )


    return dict(po)


# ============================================================
# GUARDAR ARCHIVO EN DISCO
# ============================================================

def guardar_archivo(
    archivo: UploadFile,
    gpmid: str
):

    if (
        not archivo
        or
        not archivo.filename
    ):

        return None, None


    # --------------------------------------------------------
    # Directorio por año
    # --------------------------------------------------------

    year = datetime.now().strftime(
        "%Y"
    )


    # --------------------------------------------------------
    # Limpiar GPMID para usarlo como directorio
    # --------------------------------------------------------

    gpmid_seguro = "".join(

        caracter
        if (
            caracter.isalnum()
            or
            caracter in "-_"
        )
        else "_"

        for caracter in gpmid
    )


    if not gpmid_seguro:

        gpmid_seguro = "sin_gpmid"


    directorio = (
        UPLOAD_DIR
        / year
        / gpmid_seguro
    )


    directorio.mkdir(
        parents=True,
        exist_ok=True
    )


    # --------------------------------------------------------
    # Evitar rutas enviadas desde el navegador
    # --------------------------------------------------------

    nombre_original = Path(
        archivo.filename
    ).name


    destino = (
        directorio
        / nombre_original
    )


    # --------------------------------------------------------
    # No sobrescribir archivo existente
    # --------------------------------------------------------

    if destino.exists():

        identificador = (
            uuid.uuid4()
            .hex[:8]
        )


        destino = directorio / (

            f"{destino.stem}_"
            f"{identificador}"
            f"{destino.suffix}"
        )


    # --------------------------------------------------------
    # Copiar al disco
    # --------------------------------------------------------

    with destino.open(
        "wb"
    ) as buffer:

        shutil.copyfileobj(
            archivo.file,
            buffer
        )


    return (
        destino.name,
        str(destino)
    )


# ============================================================
# ============================================================
# CLIENTES
# ============================================================
# ============================================================


# ============================================================
# LISTAR CLIENTES
# ============================================================

@app.get("/api/clients")
def listar_clientes():

    conn = get_db()

    try:

        rows = conn.execute(
            """
            SELECT *
            FROM clients

            WHERE
                activo = 1
                OR activo IS NULL

            ORDER BY
                nombre COLLATE NOCASE
            """
        ).fetchall()


    finally:

        conn.close()


    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# OBTENER CLIENTE
# ============================================================

@app.get("/api/clients/{cliente_id}")
def obtener_cliente_api(
    cliente_id: int
):

    return obtener_cliente(
        cliente_id
    )


# ============================================================
# CREAR CLIENTE
# ============================================================

@app.post("/api/clients")
def crear_cliente(

    nombre: str = Form(...),

    razon_social: str = Form(""),

    identificacion_fiscal: str = Form(""),

    pais: str = Form(""),

    impuesto_nombre: str = Form("IVA"),

    impuesto_porcentaje: float = Form(0),

    moneda: str = Form("USD"),
):

    nombre = nombre.strip()


    if not nombre:

        raise HTTPException(
            status_code=400,
            detail="El nombre del cliente es obligatorio"
        )


    if (
        impuesto_porcentaje < 0
        or
        impuesto_porcentaje > 100
    ):

        raise HTTPException(
            status_code=400,
            detail="El impuesto debe estar entre 0 y 100"
        )


    fecha_sistema = ahora()


    conn = get_db()


    try:

        # ----------------------------------------------------
        # Evitar duplicado activo
        # ----------------------------------------------------

        existente = conn.execute(
            """
            SELECT id
            FROM clients

            WHERE
                lower(trim(nombre))
                =
                lower(trim(?))

            AND (
                activo = 1
                OR activo IS NULL
            )
            """,
            (nombre,)
        ).fetchone()


        if existente:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Ya existe un cliente "
                    "con ese nombre"
                )
            )


        cursor = conn.execute(
            """
            INSERT INTO clients (

                nombre,

                razon_social,

                identificacion_fiscal,

                pais,

                impuesto_nombre,

                impuesto_porcentaje,

                moneda,

                activo,

                fecha_creacion,

                fecha_actualizacion

            )

            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, 1, ?, ?
            )
            """,
            (
                nombre,

                razon_social.strip(),

                identificacion_fiscal.strip(),

                pais.strip(),

                impuesto_nombre.strip()
                or "IVA",

                impuesto_porcentaje,

                moneda.strip()
                or "USD",

                fecha_sistema,

                fecha_sistema,
            )
        )


        cliente_id = cursor.lastrowid


        conn.commit()


    except HTTPException:

        conn.rollback()

        raise


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    return {

        "ok": True,

        "id": cliente_id,
    }


# ============================================================
# ACTUALIZAR CLIENTE
# ============================================================

@app.put("/api/clients/{cliente_id}")
def actualizar_cliente(

    cliente_id: int,

    nombre: str = Form(...),

    razon_social: str = Form(""),

    identificacion_fiscal: str = Form(""),

    pais: str = Form(""),

    impuesto_nombre: str = Form("IVA"),

    impuesto_porcentaje: float = Form(0),

    moneda: str = Form("USD"),
):

    # Comprobar que existe
    obtener_cliente(
        cliente_id
    )


    nombre = nombre.strip()


    if not nombre:

        raise HTTPException(
            status_code=400,
            detail="El nombre del cliente es obligatorio"
        )


    if (
        impuesto_porcentaje < 0
        or
        impuesto_porcentaje > 100
    ):

        raise HTTPException(
            status_code=400,
            detail="El impuesto debe estar entre 0 y 100"
        )


    conn = get_db()


    try:

        duplicado = conn.execute(
            """
            SELECT id
            FROM clients

            WHERE
                lower(trim(nombre))
                =
                lower(trim(?))

            AND id != ?

            AND (
                activo = 1
                OR activo IS NULL
            )
            """,
            (
                nombre,
                cliente_id,
            )
        ).fetchone()


        if duplicado:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Ya existe otro cliente "
                    "con ese nombre"
                )
            )


        conn.execute(
            """
            UPDATE clients

            SET
                nombre = ?,

                razon_social = ?,

                identificacion_fiscal = ?,

                pais = ?,

                impuesto_nombre = ?,

                impuesto_porcentaje = ?,

                moneda = ?,

                fecha_actualizacion = ?

            WHERE id = ?
            """,
            (
                nombre,

                razon_social.strip(),

                identificacion_fiscal.strip(),

                pais.strip(),

                impuesto_nombre.strip()
                or "IVA",

                impuesto_porcentaje,

                moneda.strip()
                or "USD",

                ahora(),

                cliente_id,
            )
        )


        conn.commit()


    except HTTPException:

        conn.rollback()

        raise


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    return {
        "ok": True
    }


# ============================================================
# DESACTIVAR CLIENTE
#
# No DELETE físico.
# Así preservamos historial.
# ============================================================

@app.delete("/api/clients/{cliente_id}")
def eliminar_cliente(
    cliente_id: int
):

    obtener_cliente(
        cliente_id
    )


    conn = get_db()


    try:

        conn.execute(
            """
            UPDATE clients

            SET
                activo = 0,
                fecha_actualizacion = ?

            WHERE id = ?
            """,
            (
                ahora(),
                cliente_id,
            )
        )


        conn.commit()


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    return {
        "ok": True
    }


# ============================================================
# ============================================================
# PURCHASE ORDERS
# ============================================================
# ============================================================


# ============================================================
# LISTAR PURCHASE ORDERS
# ============================================================

@app.get("/api/pos")
def listar_pos():

    conn = get_db()


    try:

        rows = conn.execute(
            """
            SELECT

                po.*,

                COALESCE(
                    c.nombre,
                    po.cliente
                ) AS cliente_nombre

            FROM purchase_orders po

            LEFT JOIN clients c
                ON c.id = po.cliente_id

            ORDER BY

                CASE
                    WHEN po.fecha IS NULL
                    THEN 1
                    ELSE 0
                END,

                po.fecha DESC,

                po.id DESC
            """
        ).fetchall()


    finally:

        conn.close()


    resultado = []


    for row in rows:

        item = dict(row)


        item["cliente"] = (
            item.get(
                "cliente_nombre"
            )
            or
            item.get(
                "cliente"
            )
            or
            ""
        )


        item["tiene_archivo"] = bool(
            item.get(
                "ruta_archivo"
            )
        )


        resultado.append(
            item
        )


    return resultado


# ============================================================
# OBTENER PURCHASE ORDER
# ============================================================

@app.get("/api/pos/{po_id}")
def obtener_po_api(
    po_id: int
):

    po = obtener_po(
        po_id
    )


    # --------------------------------------------------------
    # Si existe relación con cliente,
    # mostrar nombre actual del cliente.
    # --------------------------------------------------------

    if po.get(
        "cliente_id"
    ):

        conn = get_db()

        try:

            cliente = conn.execute(
                """
                SELECT nombre
                FROM clients
                WHERE id = ?
                """,
                (
                    po["cliente_id"],
                )
            ).fetchone()

        finally:

            conn.close()


        if cliente:

            po["cliente"] = (
                cliente["nombre"]
            )


    po["tiene_archivo"] = bool(
        po.get(
            "ruta_archivo"
        )
    )


    return po


# ============================================================
# CREAR PURCHASE ORDER
# ============================================================

@app.post("/api/pos")
def crear_po(

    cliente_id: int = Form(...),

    po_cliente: str = Form(...),

    gpmid: str = Form(...),

    asunto: str = Form(""),

    valor_po: float = Form(...),

    gp_porcentaje: float = Form(...),

    fecha: str = Form(...),

    fabricante: str = Form(""),

    pm: str = Form(""),

    estatus: str = Form("Recibida"),

    archivo: UploadFile | None = File(None),
):

    # --------------------------------------------------------
    # CLIENTE
    # --------------------------------------------------------

    cliente = obtener_cliente(
        cliente_id
    )


    # --------------------------------------------------------
    # VALIDACIONES
    # --------------------------------------------------------

    po_cliente = (
        po_cliente.strip()
    )


    gpmid = (
        gpmid.strip()
    )


    asunto = (
        asunto.strip()
    )


    if not po_cliente:

        raise HTTPException(
            status_code=400,
            detail=(
                "El número de PO del cliente "
                "es obligatorio"
            )
        )


    if not gpmid:

        raise HTTPException(
            status_code=400,
            detail="El GPMID es obligatorio"
        )


    if valor_po < 0:

        raise HTTPException(
            status_code=400,
            detail="El valor de la PO no puede ser negativo"
        )


    if (
        gp_porcentaje < 0
        or
        gp_porcentaje > 100
    ):

        raise HTTPException(
            status_code=400,
            detail="GP debe estar entre 0 y 100"
        )


    # --------------------------------------------------------
    # ARCHIVO
    # --------------------------------------------------------

    nombre_archivo = None

    ruta_archivo = None


    if (
        archivo
        and
        archivo.filename
    ):

        (
            nombre_archivo,
            ruta_archivo
        ) = guardar_archivo(
            archivo,
            gpmid
        )


    # --------------------------------------------------------
    # SNAPSHOT FINANCIERO DEL CLIENTE
    #
    # Importante:
    # la PO guarda moneda e impuesto actuales.
    # Si luego cambia el cliente, la PO histórica
    # conserva estos valores.
    # --------------------------------------------------------

    moneda = (
        cliente.get("moneda")
        or
        "USD"
    )


    impuesto_nombre = (
        cliente.get(
            "impuesto_nombre"
        )
        or
        "IVA"
    )


    impuesto_porcentaje = numero_seguro(
        cliente.get(
            "impuesto_porcentaje"
        )
    )


    fecha_sistema = ahora()


    conn = get_db()


    try:

        cursor = conn.execute(
            """
            INSERT INTO purchase_orders (

                cliente,

                cliente_id,

                po_cliente,

                gpmid,

                asunto,

                valor_po,

                gp_porcentaje,

                moneda,

                fecha,

                fabricante,

                pm,

                estatus,

                impuesto_nombre,

                impuesto_porcentaje,

                nombre_archivo,

                ruta_archivo,

                fecha_creacion,

                fecha_actualizacion

            )

            VALUES (

                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?

            )
            """,
            (
                cliente["nombre"],

                cliente_id,

                po_cliente,

                gpmid,

                asunto,

                valor_po,

                gp_porcentaje,

                moneda,

                fecha,

                fabricante.strip(),

                pm.strip(),

                estatus,

                impuesto_nombre,

                impuesto_porcentaje,

                nombre_archivo,

                ruta_archivo,

                fecha_sistema,

                fecha_sistema,
            )
        )


        po_id = cursor.lastrowid


        conn.commit()


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    return {

        "ok": True,

        "id": po_id,
    }


# ============================================================
# ACTUALIZAR PURCHASE ORDER
# ============================================================

@app.put("/api/pos/{po_id}")
def actualizar_po(

    po_id: int,

    cliente_id: int = Form(...),

    po_cliente: str = Form(...),

    gpmid: str = Form(...),

    asunto: str = Form(""),

    valor_po: float = Form(...),

    gp_porcentaje: float = Form(...),

    fecha: str = Form(...),

    fabricante: str = Form(""),

    pm: str = Form(""),

    estatus: str = Form("Recibida"),

    archivo: UploadFile | None = File(None),
):

    # --------------------------------------------------------
    # PO EXISTENTE
    # --------------------------------------------------------

    po_actual = obtener_po(
        po_id
    )


    # --------------------------------------------------------
    # CLIENTE
    # --------------------------------------------------------

    cliente = obtener_cliente(
        cliente_id
    )


    # --------------------------------------------------------
    # VALIDACIONES
    # --------------------------------------------------------

    po_cliente = (
        po_cliente.strip()
    )


    gpmid = (
        gpmid.strip()
    )


    asunto = (
        asunto.strip()
    )


    if not po_cliente:

        raise HTTPException(
            status_code=400,
            detail=(
                "El número de PO del cliente "
                "es obligatorio"
            )
        )


    if not gpmid:

        raise HTTPException(
            status_code=400,
            detail="El GPMID es obligatorio"
        )


    if valor_po < 0:

        raise HTTPException(
            status_code=400,
            detail="El valor de la PO no puede ser negativo"
        )


    if (
        gp_porcentaje < 0
        or
        gp_porcentaje > 100
    ):

        raise HTTPException(
            status_code=400,
            detail="GP debe estar entre 0 y 100"
        )


    # --------------------------------------------------------
    # CONSERVAR ARCHIVO ANTERIOR
    # --------------------------------------------------------

    nombre_archivo = (
        po_actual.get(
            "nombre_archivo"
        )
    )


    ruta_archivo = (
        po_actual.get(
            "ruta_archivo"
        )
    )


    # --------------------------------------------------------
    # Si llega uno nuevo, guardar el nuevo.
    #
    # NO borramos el archivo anterior del disco.
    # --------------------------------------------------------

    if (
        archivo
        and
        archivo.filename
    ):

        (
            nombre_archivo,
            ruta_archivo
        ) = guardar_archivo(
            archivo,
            gpmid
        )


    # --------------------------------------------------------
    # CONFIGURACIÓN FINANCIERA
    #
    # Si cambia el cliente de la PO,
    # se toma la configuración del cliente seleccionado.
    #
    # Si sigue siendo el mismo cliente, preservamos el snapshot
    # histórico que ya tenía la PO.
    # --------------------------------------------------------

    cliente_anterior_id = (
        po_actual.get(
            "cliente_id"
        )
    )


    if (
        cliente_anterior_id
        and
        int(cliente_anterior_id)
        ==
        int(cliente_id)
    ):

        moneda = (
            po_actual.get(
                "moneda"
            )
            or
            cliente.get(
                "moneda"
            )
            or
            "USD"
        )


        impuesto_nombre = (
            po_actual.get(
                "impuesto_nombre"
            )
            or
            cliente.get(
                "impuesto_nombre"
            )
            or
            "IVA"
        )


        impuesto_porcentaje = numero_seguro(

            po_actual.get(
                "impuesto_porcentaje"
            )

        )


    else:

        moneda = (
            cliente.get(
                "moneda"
            )
            or
            "USD"
        )


        impuesto_nombre = (
            cliente.get(
                "impuesto_nombre"
            )
            or
            "IVA"
        )


        impuesto_porcentaje = numero_seguro(

            cliente.get(
                "impuesto_porcentaje"
            )

        )


    conn = get_db()


    try:

        conn.execute(
            """
            UPDATE purchase_orders

            SET

                cliente = ?,

                cliente_id = ?,

                po_cliente = ?,

                gpmid = ?,

                asunto = ?,

                valor_po = ?,

                gp_porcentaje = ?,

                moneda = ?,

                fecha = ?,

                fabricante = ?,

                pm = ?,

                estatus = ?,

                impuesto_nombre = ?,

                impuesto_porcentaje = ?,

                nombre_archivo = ?,

                ruta_archivo = ?,

                fecha_actualizacion = ?

            WHERE id = ?
            """,
            (
                cliente["nombre"],

                cliente_id,

                po_cliente,

                gpmid,

                asunto,

                valor_po,

                gp_porcentaje,

                moneda,

                fecha,

                fabricante.strip(),

                pm.strip(),

                estatus,

                impuesto_nombre,

                impuesto_porcentaje,

                nombre_archivo,

                ruta_archivo,

                ahora(),

                po_id,
            )
        )


        conn.commit()


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    return {
        "ok": True
    }


# ============================================================
# DESCARGAR ARCHIVO
# ============================================================

@app.get("/api/pos/{po_id}/archivo")
def descargar_archivo(
    po_id: int
):

    po = obtener_po(
        po_id
    )


    ruta_archivo = (
        po.get(
            "ruta_archivo"
        )
    )


    if not ruta_archivo:

        raise HTTPException(
            status_code=404,
            detail=(
                "Esta Purchase Order "
                "no tiene archivo"
            )
        )


    ruta = Path(
        ruta_archivo
    )


    if not ruta.exists():

        raise HTTPException(
            status_code=404,
            detail=(
                "El archivo registrado "
                "no existe en el disco"
            )
        )


    return FileResponse(

        path=ruta,

        filename=(
            po.get(
                "nombre_archivo"
            )
            or
            ruta.name
        )
    )


# ============================================================
# ELIMINAR PO
# ============================================================

@app.delete("/api/pos/{po_id}")
def eliminar_po(
    po_id: int
):

    # Verificar existencia
    obtener_po(
        po_id
    )


    conn = get_db()


    try:

        conn.execute(
            """
            DELETE FROM purchase_orders
            WHERE id = ?
            """,
            (po_id,)
        )


        conn.commit()


    except Exception:

        conn.rollback()

        raise


    finally:

        conn.close()


    # --------------------------------------------------------
    # IMPORTANTE:
    #
    # NO eliminamos el archivo físico.
    #
    # Esto protege el documento incluso si alguien elimina
    # accidentalmente el registro.
    # --------------------------------------------------------

    return {
        "ok": True
    }


# ============================================================
# CONVERSIÓN NUMÉRICA SEGURA
# ============================================================

def numero_seguro(
    valor
):

    try:

        if valor is None:

            return 0.0


        return float(
            valor
        )


    except (
        TypeError,
        ValueError
    ):

        return 0.0




# ============================================================
# ============================================================
# COTIZADOR
# ============================================================
# ============================================================

PRODUCT_TYPES = {
    "hardware",
    "software",
    "servicios",
}


def normalizar_tipo_producto(valor: str):

    tipo = (valor or "").strip().lower()

    aliases = {
        "service": "servicios",
        "services": "servicios",
        "servicio": "servicios",
        "hw": "hardware",
        "sw": "software",
    }

    tipo = aliases.get(
        tipo,
        tipo
    )

    if tipo not in PRODUCT_TYPES:

        raise HTTPException(
            status_code=400,
            detail=(
                "Tipo de producto inválido. "
                "Use hardware, software o servicios."
            )
        )

    return tipo


def validar_porcentaje(
    valor: float,
    nombre: str
):

    if valor < 0 or valor > 100:

        raise HTTPException(
            status_code=400,
            detail=(
                f"{nombre} debe estar "
                "entre 0 y 100"
            )
        )


class QuotationItemInput(BaseModel):

    sku: str

    description: str = ""

    product_type: str

    list_price: float = Field(
        ge=0
    )

    discount_percentage: float = Field(
        default=0,
        ge=0,
        le=100
    )

    quantity: float = Field(
        default=1,
        gt=0
    )

    gp_percentage: float = Field(
        default=0,
        ge=0,
        lt=100
    )


class QuotationInput(BaseModel):

    quotation_number: str

    client_id: int

    asunto: str = ""

    fecha: str

    valida_hasta: str = ""

    estatus: str = "Borrador"

    items: List[QuotationItemInput]


class ClientProductTaxInput(BaseModel):

    product_type: str

    tax_name: str = ""

    tax_percentage: float = Field(
        default=0,
        ge=0,
        le=100
    )


def obtener_impuestos_producto_cliente(
    conn,
    client_id: int
):

    rows = conn.execute(
        """
        SELECT
            product_type,
            tax_name,
            tax_percentage
        FROM client_product_taxes
        WHERE client_id = ?
        """,
        (client_id,)
    ).fetchall()

    resultado = {

        "hardware": {
            "tax_name": "",
            "tax_percentage": 0.0,
        },

        "software": {
            "tax_name": "",
            "tax_percentage": 0.0,
        },

        "servicios": {
            "tax_name": "",
            "tax_percentage": 0.0,
        },
    }

    for row in rows:

        tipo = normalizar_tipo_producto(
            row["product_type"]
        )

        resultado[tipo] = {
            "tax_name":
                row["tax_name"] or "",

            "tax_percentage":
                numero_seguro(
                    row["tax_percentage"]
                ),
        }

    return resultado


def calcular_linea_cotizacion(
    item,
    impuesto_producto,
    iva_nombre,
    iva_porcentaje
):

    lista = numero_seguro(
        item.list_price
    )

    descuento = numero_seguro(
        item.discount_percentage
    )

    cantidad = numero_seguro(
        item.quantity
    )

    gp_pct = numero_seguro(
        item.gp_percentage
    )

    validar_porcentaje(
        descuento,
        "Descuento"
    )

    # 100% de GP haría división por cero.
    if gp_pct < 0 or gp_pct >= 100:

        raise HTTPException(
            status_code=400,
            detail=(
                "GP por línea debe ser "
                "mayor o igual a 0 y menor a 100"
            )
        )

    if lista < 0:

        raise HTTPException(
            status_code=400,
            detail=(
                "El precio de lista "
                "no puede ser negativo"
            )
        )

    if cantidad <= 0:

        raise HTTPException(
            status_code=400,
            detail=(
                "La cantidad debe ser "
                "mayor que cero"
            )
        )

    # Precio lista es manual.
    # El descuento determina el costo de compra.
    unit_cost = (
        lista
        *
        (1 - descuento / 100)
    )

    total_cost = (
        unit_cost
        *
        cantidad
    )

    # GP es margen sobre venta:
    # GP = (Venta - Costo) / Venta
    unit_sale_price = (
        unit_cost
        /
        (1 - gp_pct / 100)
    )

    sale_total = (
        unit_sale_price
        *
        cantidad
    )

    product_tax_name = (
        impuesto_producto.get(
            "tax_name"
        )
        or ""
    )

    product_tax_percentage = numero_seguro(
        impuesto_producto.get(
            "tax_percentage"
        )
    )

    product_tax_amount = (
        sale_total
        *
        product_tax_percentage
        /
        100
    )

    iva_percentage = numero_seguro(
        iva_porcentaje
    )

    # Por ahora el IVA se calcula sobre la venta de la línea.
    # Queda guardado como snapshot histórico.
    iva_amount = (
        sale_total
        *
        iva_percentage
        /
        100
    )

    line_total = (
        sale_total
        +
        product_tax_amount
        +
        iva_amount
    )

    return {
        "unit_cost": unit_cost,
        "total_cost": total_cost,
        "unit_sale_price": unit_sale_price,
        "sale_total": sale_total,
        "product_tax_name":
            product_tax_name,
        "product_tax_percentage":
            product_tax_percentage,
        "product_tax_amount":
            product_tax_amount,
        "iva_name":
            iva_nombre,
        "iva_percentage":
            iva_percentage,
        "iva_amount":
            iva_amount,
        "line_total":
            line_total,
    }


def obtener_cotizacion_completa(
    quotation_id: int
):

    conn = get_db()

    try:

        quote = conn.execute(
            """
            SELECT *
            FROM quotations
            WHERE id = ?
            """,
            (quotation_id,)
        ).fetchone()

        if not quote:

            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada"
            )

        items = conn.execute(
            """
            SELECT *
            FROM quotation_items
            WHERE quotation_id = ?
            ORDER BY line_number, id
            """,
            (quotation_id,)
        ).fetchall()

    finally:

        conn.close()

    resultado = dict(
        quote
    )

    resultado["items"] = [
        dict(row)
        for row in items
    ]

    return resultado


# ============================================================
# IMPUESTOS DEL COTIZADOR POR CLIENTE
# ============================================================

@app.get(
    "/api/clients/{cliente_id}/quotation-taxes"
)
def obtener_impuestos_cotizador_cliente(
    cliente_id: int
):

    cliente = obtener_cliente(
        cliente_id
    )

    conn = get_db()

    try:

        product_taxes = (
            obtener_impuestos_producto_cliente(
                conn,
                cliente_id
            )
        )

    finally:

        conn.close()

    return {
        "client_id":
            cliente_id,

        "client_name":
            cliente.get("nombre") or "",

        "currency":
            cliente.get("moneda") or "USD",

        "iva": {
            "tax_name":
                cliente.get(
                    "impuesto_nombre"
                )
                or "IVA",

            "tax_percentage":
                numero_seguro(
                    cliente.get(
                        "impuesto_porcentaje"
                    )
                ),
        },

        "product_taxes":
            product_taxes,
    }


@app.put(
    "/api/clients/{cliente_id}/quotation-taxes/{product_type}"
)
def guardar_impuesto_producto_cliente(
    cliente_id: int,
    product_type: str,
    data: ClientProductTaxInput
):

    obtener_cliente(
        cliente_id
    )

    tipo_url = normalizar_tipo_producto(
        product_type
    )

    tipo_body = normalizar_tipo_producto(
        data.product_type
    )

    if tipo_url != tipo_body:

        raise HTTPException(
            status_code=400,
            detail=(
                "El tipo de producto de la URL "
                "no coincide con el enviado."
            )
        )

    validar_porcentaje(
        data.tax_percentage,
        "Impuesto"
    )

    fecha_sistema = ahora()

    conn = get_db()

    try:

        existente = conn.execute(
            """
            SELECT id
            FROM client_product_taxes
            WHERE client_id = ?
              AND product_type = ?
            """,
            (
                cliente_id,
                tipo_url,
            )
        ).fetchone()

        if existente:

            conn.execute(
                """
                UPDATE client_product_taxes
                SET
                    tax_name = ?,
                    tax_percentage = ?,
                    fecha_actualizacion = ?
                WHERE id = ?
                """,
                (
                    data.tax_name.strip(),
                    data.tax_percentage,
                    fecha_sistema,
                    existente["id"],
                )
            )

        else:

            conn.execute(
                """
                INSERT INTO client_product_taxes (
                    client_id,
                    product_type,
                    tax_name,
                    tax_percentage,
                    fecha_creacion,
                    fecha_actualizacion
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cliente_id,
                    tipo_url,
                    data.tax_name.strip(),
                    data.tax_percentage,
                    fecha_sistema,
                    fecha_sistema,
                )
            )

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()

    return {
        "ok": True
    }


# ============================================================
# COTIZACIONES
# ============================================================

@app.get("/api/quotations")
def listar_cotizaciones():

    conn = get_db()

    try:

        rows = conn.execute(
            """
            SELECT *
            FROM quotations
            ORDER BY
                fecha DESC,
                quotation_number DESC,
                version DESC,
                id DESC
            """
        ).fetchall()

    finally:

        conn.close()

    return [
        dict(row)
        for row in rows
    ]


@app.get("/api/quotations/{quotation_id}")
def obtener_cotizacion_api(
    quotation_id: int
):

    return obtener_cotizacion_completa(
        quotation_id
    )


@app.post("/api/quotations")
def crear_cotizacion(
    data: QuotationInput
):

    cliente = obtener_cliente(
        data.client_id
    )

    numero = (
        data.quotation_number
        .strip()
    )

    if not numero:

        raise HTTPException(
            status_code=400,
            detail=(
                "El número de cotización "
                "es obligatorio"
            )
        )

    if not data.fecha.strip():

        raise HTTPException(
            status_code=400,
            detail=(
                "La fecha de cotización "
                "es obligatoria"
            )
        )

    if not data.items:

        raise HTTPException(
            status_code=400,
            detail=(
                "La cotización debe tener "
                "al menos una línea"
            )
        )

    conn = get_db()

    try:

        # La primera creación de un número empieza en v1.
        existente = conn.execute(
            """
            SELECT MAX(version) AS max_version
            FROM quotations
            WHERE quotation_number = ?
            """,
            (numero,)
        ).fetchone()

        if (
            existente
            and
            existente["max_version"] is not None
        ):

            raise HTTPException(
                status_code=409,
                detail=(
                    "Ese número de cotización ya existe. "
                    "Use el endpoint de nueva versión."
                )
            )

        version = 1

        product_taxes = (
            obtener_impuestos_producto_cliente(
                conn,
                data.client_id
            )
        )

        iva_nombre = (
            cliente.get(
                "impuesto_nombre"
            )
            or "IVA"
        )

        iva_porcentaje = numero_seguro(
            cliente.get(
                "impuesto_porcentaje"
            )
        )

        moneda = (
            cliente.get("moneda")
            or "USD"
        )

        lineas = []

        subtotal_venta = 0.0
        total_costo = 0.0
        product_tax_total = 0.0
        iva_total = 0.0

        for indice, item in enumerate(
            data.items,
            start=1
        ):

            sku = item.sku.strip()

            if not sku:

                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"El SKU de la línea "
                        f"{indice} es obligatorio"
                    )
                )

            tipo = normalizar_tipo_producto(
                item.product_type
            )

            calculo = calcular_linea_cotizacion(
                item,
                product_taxes[tipo],
                iva_nombre,
                iva_porcentaje
            )

            lineas.append(
                (
                    indice,
                    sku,
                    item.description.strip(),
                    tipo,
                    item,
                    calculo,
                )
            )

            subtotal_venta += (
                calculo["sale_total"]
            )

            total_costo += (
                calculo["total_cost"]
            )

            product_tax_total += (
                calculo[
                    "product_tax_amount"
                ]
            )

            iva_total += (
                calculo["iva_amount"]
            )

        gross_profit = (
            subtotal_venta
            -
            total_costo
        )

        gross_profit_percentage = (
            (
                gross_profit
                /
                subtotal_venta
                *
                100
            )
            if subtotal_venta
            else 0.0
        )

        grand_total = (
            subtotal_venta
            +
            product_tax_total
            +
            iva_total
        )

        fecha_sistema = ahora()

        cursor = conn.execute(
            """
            INSERT INTO quotations (

                quotation_number,
                version,
                client_id,
                client_name,
                asunto,
                fecha,
                valida_hasta,
                moneda,
                estatus,
                iva_nombre,
                iva_porcentaje,
                subtotal_venta,
                total_costo,
                gross_profit,
                gross_profit_percentage,
                product_tax_total,
                iva_total,
                grand_total,
                fecha_creacion,
                fecha_actualizacion

            )
            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                ?, ?
            )
            """,
            (
                numero,
                version,
                data.client_id,
                cliente["nombre"],
                data.asunto.strip(),
                data.fecha.strip(),
                data.valida_hasta.strip(),
                moneda,
                data.estatus.strip()
                    or "Borrador",
                iva_nombre,
                iva_porcentaje,
                subtotal_venta,
                total_costo,
                gross_profit,
                gross_profit_percentage,
                product_tax_total,
                iva_total,
                grand_total,
                fecha_sistema,
                fecha_sistema,
            )
        )

        quotation_id = (
            cursor.lastrowid
        )

        for (
            indice,
            sku,
            descripcion,
            tipo,
            item,
            calculo
        ) in lineas:

            conn.execute(
                """
                INSERT INTO quotation_items (

                    quotation_id,
                    line_number,
                    sku,
                    description,
                    product_type,
                    list_price,
                    discount_percentage,
                    quantity,
                    unit_cost,
                    total_cost,
                    gp_percentage,
                    unit_sale_price,
                    sale_total,
                    product_tax_name,
                    product_tax_percentage,
                    product_tax_amount,
                    iva_name,
                    iva_percentage,
                    iva_amount,
                    line_total

                )
                VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?
                )
                """,
                (
                    quotation_id,
                    indice,
                    sku,
                    descripcion,
                    tipo,
                    item.list_price,
                    item.discount_percentage,
                    item.quantity,
                    calculo["unit_cost"],
                    calculo["total_cost"],
                    item.gp_percentage,
                    calculo["unit_sale_price"],
                    calculo["sale_total"],
                    calculo[
                        "product_tax_name"
                    ],
                    calculo[
                        "product_tax_percentage"
                    ],
                    calculo[
                        "product_tax_amount"
                    ],
                    calculo["iva_name"],
                    calculo[
                        "iva_percentage"
                    ],
                    calculo["iva_amount"],
                    calculo["line_total"],
                )
            )

        conn.commit()

    except HTTPException:

        conn.rollback()

        raise

    except sqlite3.IntegrityError as exc:

        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "Conflicto al guardar la cotización: "
                f"{exc}"
            )
        )

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()

    return obtener_cotizacion_completa(
        quotation_id
    )


@app.post(
    "/api/quotations/{quotation_id}/new-version"
)
def crear_nueva_version_cotizacion(
    quotation_id: int,
    data: QuotationInput
):

    anterior = obtener_cotizacion_completa(
        quotation_id
    )

    if (
        data.quotation_number.strip()
        !=
        anterior["quotation_number"]
    ):

        raise HTTPException(
            status_code=400,
            detail=(
                "Una nueva versión debe conservar "
                "el mismo número de cotización."
            )
        )

    cliente = obtener_cliente(
        data.client_id
    )

    if not data.items:

        raise HTTPException(
            status_code=400,
            detail=(
                "La cotización debe tener "
                "al menos una línea"
            )
        )

    conn = get_db()

    try:

        row = conn.execute(
            """
            SELECT MAX(version) AS max_version
            FROM quotations
            WHERE quotation_number = ?
            """,
            (
                anterior[
                    "quotation_number"
                ],
            )
        ).fetchone()

        version = (
            numero_seguro(
                row["max_version"]
            )
            + 1
        )

        version = int(
            version
        )

        product_taxes = (
            obtener_impuestos_producto_cliente(
                conn,
                data.client_id
            )
        )

        iva_nombre = (
            cliente.get(
                "impuesto_nombre"
            )
            or "IVA"
        )

        iva_porcentaje = numero_seguro(
            cliente.get(
                "impuesto_porcentaje"
            )
        )

        moneda = (
            cliente.get("moneda")
            or "USD"
        )

        lineas = []

        subtotal_venta = 0.0
        total_costo = 0.0
        product_tax_total = 0.0
        iva_total = 0.0

        for indice, item in enumerate(
            data.items,
            start=1
        ):

            sku = item.sku.strip()

            if not sku:

                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"El SKU de la línea "
                        f"{indice} es obligatorio"
                    )
                )

            tipo = normalizar_tipo_producto(
                item.product_type
            )

            calculo = calcular_linea_cotizacion(
                item,
                product_taxes[tipo],
                iva_nombre,
                iva_porcentaje
            )

            lineas.append(
                (
                    indice,
                    sku,
                    item.description.strip(),
                    tipo,
                    item,
                    calculo,
                )
            )

            subtotal_venta += (
                calculo["sale_total"]
            )

            total_costo += (
                calculo["total_cost"]
            )

            product_tax_total += (
                calculo[
                    "product_tax_amount"
                ]
            )

            iva_total += (
                calculo["iva_amount"]
            )

        gross_profit = (
            subtotal_venta
            -
            total_costo
        )

        gross_profit_percentage = (
            (
                gross_profit
                /
                subtotal_venta
                *
                100
            )
            if subtotal_venta
            else 0.0
        )

        grand_total = (
            subtotal_venta
            +
            product_tax_total
            +
            iva_total
        )

        fecha_sistema = ahora()

        cursor = conn.execute(
            """
            INSERT INTO quotations (

                quotation_number,
                version,
                client_id,
                client_name,
                asunto,
                fecha,
                valida_hasta,
                moneda,
                estatus,
                iva_nombre,
                iva_porcentaje,
                subtotal_venta,
                total_costo,
                gross_profit,
                gross_profit_percentage,
                product_tax_total,
                iva_total,
                grand_total,
                fecha_creacion,
                fecha_actualizacion

            )
            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                ?, ?
            )
            """,
            (
                anterior[
                    "quotation_number"
                ],
                version,
                data.client_id,
                cliente["nombre"],
                data.asunto.strip(),
                data.fecha.strip(),
                data.valida_hasta.strip(),
                moneda,
                data.estatus.strip()
                    or "Borrador",
                iva_nombre,
                iva_porcentaje,
                subtotal_venta,
                total_costo,
                gross_profit,
                gross_profit_percentage,
                product_tax_total,
                iva_total,
                grand_total,
                fecha_sistema,
                fecha_sistema,
            )
        )

        nuevo_id = (
            cursor.lastrowid
        )

        for (
            indice,
            sku,
            descripcion,
            tipo,
            item,
            calculo
        ) in lineas:

            conn.execute(
                """
                INSERT INTO quotation_items (

                    quotation_id,
                    line_number,
                    sku,
                    description,
                    product_type,
                    list_price,
                    discount_percentage,
                    quantity,
                    unit_cost,
                    total_cost,
                    gp_percentage,
                    unit_sale_price,
                    sale_total,
                    product_tax_name,
                    product_tax_percentage,
                    product_tax_amount,
                    iva_name,
                    iva_percentage,
                    iva_amount,
                    line_total

                )
                VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?
                )
                """,
                (
                    nuevo_id,
                    indice,
                    sku,
                    descripcion,
                    tipo,
                    item.list_price,
                    item.discount_percentage,
                    item.quantity,
                    calculo["unit_cost"],
                    calculo["total_cost"],
                    item.gp_percentage,
                    calculo["unit_sale_price"],
                    calculo["sale_total"],
                    calculo[
                        "product_tax_name"
                    ],
                    calculo[
                        "product_tax_percentage"
                    ],
                    calculo[
                        "product_tax_amount"
                    ],
                    calculo["iva_name"],
                    calculo[
                        "iva_percentage"
                    ],
                    calculo["iva_amount"],
                    calculo["line_total"],
                )
            )

        conn.commit()

    except HTTPException:

        conn.rollback()

        raise

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()

    return obtener_cotizacion_completa(
        nuevo_id
    )



# ============================================================
# EXPORTAR ESTADÍSTICAS A EXCEL
# ============================================================

@app.get("/api/export/statistics")
def exportar_estadisticas(

    fecha_desde: str = "",
    fecha_hasta: str = "",

    cliente: str = "",
    fabricante: str = "",
    pm: str = "",
    estatus: str = "",

    buscar: str = "",
):

    conn = get_db()

    try:

        # ====================================================
        # QUERY
        # ====================================================

        sql = """
            SELECT
                po.*
            FROM purchase_orders po
            WHERE 1 = 1
        """

        parametros = []


        # ----------------------------------------------------
        # FECHAS
        # ----------------------------------------------------

        if fecha_desde:

            sql += """
                AND po.fecha >= ?
            """

            parametros.append(
                fecha_desde
            )


        if fecha_hasta:

            sql += """
                AND po.fecha <= ?
            """

            parametros.append(
                fecha_hasta
            )


        # ----------------------------------------------------
        # CLIENTE
        # ----------------------------------------------------

        if cliente:

            sql += """
                AND po.cliente = ?
            """

            parametros.append(
                cliente
            )


        # ----------------------------------------------------
        # FABRICANTE
        # ----------------------------------------------------

        if fabricante:

            sql += """
                AND po.fabricante = ?
            """

            parametros.append(
                fabricante
            )


        # ----------------------------------------------------
        # PM
        # ----------------------------------------------------

        if pm:

            sql += """
                AND po.pm = ?
            """

            parametros.append(
                pm
            )


        # ----------------------------------------------------
        # ESTATUS
        # ----------------------------------------------------

        if estatus:

            sql += """
                AND po.estatus = ?
            """

            parametros.append(
                estatus
            )


        # ----------------------------------------------------
        # BUSCADOR GENERAL
        # ----------------------------------------------------

        if buscar:

            patron = (
                f"%{buscar}%"
            )

            sql += """
                AND (
                    po.cliente LIKE ?
                    OR po.po_cliente LIKE ?
                    OR po.gpmid LIKE ?
                    OR po.asunto LIKE ?
                    OR po.fabricante LIKE ?
                    OR po.pm LIKE ?
                    OR po.estatus LIKE ?
                    OR po.nombre_archivo LIKE ?
                )
            """

            parametros.extend(
                [patron] * 8
            )


        sql += """
            ORDER BY
                po.fecha DESC,
                po.id DESC
        """


        rows = conn.execute(
            sql,
            parametros
        ).fetchall()


    finally:

        conn.close()


    datos = [
        dict(row)
        for row in rows
    ]


    # ========================================================
    # FUNCIONES FINANCIERAS
    # ========================================================

    def numero(valor):

        try:

            if valor is None:
                return 0.0

            return float(valor)

        except (
            ValueError,
            TypeError
        ):

            return 0.0


    def calcular(po):

        venta = numero(
            po.get("valor_po")
        )

        gp_porcentaje = numero(
            po.get("gp_porcentaje")
        )

        impuesto_porcentaje = numero(
            po.get("impuesto_porcentaje")
        )


        gp = (
            venta
            *
            gp_porcentaje
            /
            100
        )


        costo = (
            venta
            -
            gp
        )


        impuesto = (
            venta
            *
            impuesto_porcentaje
            /
            100
        )


        total = (
            venta
            +
            impuesto
        )


        return {

            "venta": venta,

            "costo": costo,

            "gp": gp,

            "gp_porcentaje":
                gp_porcentaje,

            "impuesto":
                impuesto,

            "total":
                total,
        }


    # ========================================================
    # CREAR WORKBOOK
    # ========================================================

    wb = Workbook()


    # ========================================================
    # ESTILOS
    # ========================================================

    fill_header = PatternFill(
        "solid",
        fgColor="1F4E78"
    )


    fill_title = PatternFill(
        "solid",
        fgColor="D9EAF7"
    )


    font_header = Font(
        color="FFFFFF",
        bold=True
    )


    font_title = Font(
        bold=True,
        size=14
    )


    font_bold = Font(
        bold=True
    )


    border = Border(

        bottom=Side(
            style="thin",
            color="D9D9D9"
        )
    )


    money_format = (
        '#,##0.00'
    )


    percent_format = (
        '0.00%'
    )


    # ========================================================
    # UTILIDADES EXCEL
    # ========================================================

    def estilo_header(ws):

        for cell in ws[1]:

            cell.fill = fill_header
            cell.font = font_header

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center"
            )


    def ajustar_columnas(ws):

        for column_cells in ws.columns:

            max_length = 0

            letra = (
                column_cells[0]
                .column_letter
            )


            for cell in column_cells:

                try:

                    longitud = len(
                        str(
                            cell.value
                            if cell.value is not None
                            else ""
                        )
                    )

                    max_length = max(
                        max_length,
                        longitud
                    )

                except Exception:

                    pass


            ws.column_dimensions[
                letra
            ].width = min(
                max_length + 3,
                45
            )


    # ========================================================
    # CALCULAR TOTALES
    # ========================================================

    total_venta = 0.0
    total_costo = 0.0
    total_gp = 0.0
    total_impuesto = 0.0
    total_general = 0.0


    for po in datos:

        calc = calcular(po)

        total_venta += (
            calc["venta"]
        )

        total_costo += (
            calc["costo"]
        )

        total_gp += (
            calc["gp"]
        )

        total_impuesto += (
            calc["impuesto"]
        )

        total_general += (
            calc["total"]
        )


    if total_venta:

        gp_consolidado = (
            total_gp
            /
            total_venta
        )

    else:

        gp_consolidado = 0


    # ========================================================
    # HOJA 1 - RESUMEN
    # ========================================================

    ws = wb.active

    ws.title = "Resumen"


    ws["A1"] = (
        "Reporte de Purchase Orders"
    )

    ws["A1"].font = Font(
        bold=True,
        size=18
    )


    ws["A3"] = "Fecha generación"

    ws["B3"] = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


    ws["A5"] = "Cantidad de PO"
    ws["B5"] = len(datos)


    ws["A6"] = "Venta"
    ws["B6"] = total_venta


    ws["A7"] = "Costo"
    ws["B7"] = total_costo


    ws["A8"] = "Gross Profit"
    ws["B8"] = total_gp


    ws["A9"] = "GP %"
    ws["B9"] = gp_consolidado


    ws["A10"] = "Impuestos"
    ws["B10"] = total_impuesto


    ws["A11"] = "Total con impuestos"
    ws["B11"] = total_general


    for row in range(
        5,
        12
    ):

        ws[
            f"A{row}"
        ].font = font_bold


    for row in [
        6,
        7,
        8,
        10,
        11
    ]:

        ws[
            f"B{row}"
        ].number_format = (
            money_format
        )


    ws["B9"].number_format = (
        percent_format
    )


    # --------------------------------------------------------
    # FILTROS UTILIZADOS
    # --------------------------------------------------------

    ws["D3"] = "Filtros aplicados"
    ws["D3"].font = font_title


    filtros = [

        (
            "Fecha desde",
            fecha_desde or "Todas"
        ),

        (
            "Fecha hasta",
            fecha_hasta or "Todas"
        ),

        (
            "Cliente",
            cliente or "Todos"
        ),

        (
            "Fabricante",
            fabricante or "Todos"
        ),

        (
            "Project Manager",
            pm or "Todos"
        ),

        (
            "Estatus",
            estatus or "Todos"
        ),

        (
            "Buscar",
            buscar or "—"
        ),
    ]


    fila = 4


    for nombre, valor in filtros:

        ws.cell(
            fila,
            4,
            nombre
        ).font = font_bold

        ws.cell(
            fila,
            5,
            valor
        )

        fila += 1


    ajustar_columnas(ws)


    # ========================================================
    # HOJA 2 - DETALLE PO
    # ========================================================

    ws = wb.create_sheet(
        "Detalle PO"
    )


    headers = [

        "Cliente",
        "PO Cliente",
        "GPMID",
        "Asunto",
        "Fecha",
        "Fabricante",
        "Project Manager",
        "Estatus",

        "Moneda",

        "Venta",
        "GP %",
        "Gross Profit",
        "Costo",

        "Impuesto",
        "Impuesto %",
        "Valor Impuesto",

        "Total",

        "Archivo",
    ]


    ws.append(
        headers
    )


    estilo_header(ws)


    for po in datos:

        calc = calcular(po)


        ws.append([

            po.get("cliente") or "",

            po.get("po_cliente") or "",

            po.get("gpmid") or "",

            po.get("asunto") or "",

            po.get("fecha") or "",

            po.get("fabricante") or "",

            po.get("pm") or "",

            po.get("estatus") or "",

            po.get("moneda") or "",

            calc["venta"],

            calc["gp_porcentaje"] / 100,

            calc["gp"],

            calc["costo"],

            po.get(
                "impuesto_nombre"
            ) or "",

            numero(
                po.get(
                    "impuesto_porcentaje"
                )
            ) / 100,

            calc["impuesto"],

            calc["total"],

            po.get(
                "nombre_archivo"
            ) or "",
        ])


    for row in range(
        2,
        ws.max_row + 1
    ):

        for col in [
            10,
            12,
            13,
            16,
            17
        ]:

            ws.cell(
                row,
                col
            ).number_format = (
                money_format
            )


        ws.cell(
            row,
            11
        ).number_format = (
            percent_format
        )


        ws.cell(
            row,
            15
        ).number_format = (
            percent_format
        )


    ws.freeze_panes = "A2"

    ws.auto_filter.ref = (
        ws.dimensions
    )


    ajustar_columnas(ws)


    # ========================================================
    # FUNCIÓN DE AGRUPACIÓN
    # ========================================================

    def agrupar(
        campo,
        valor_vacio="Sin definir"
    ):

        grupos = defaultdict(
            lambda: {

                "cantidad": 0,

                "venta": 0.0,

                "costo": 0.0,

                "gp": 0.0,

                "impuesto": 0.0,

                "total": 0.0,
            }
        )


        for po in datos:

            clave = (
                po.get(campo)
                or
                valor_vacio
            )


            calc = calcular(po)


            grupo = grupos[
                str(clave)
            ]


            grupo[
                "cantidad"
            ] += 1


            grupo[
                "venta"
            ] += calc["venta"]


            grupo[
                "costo"
            ] += calc["costo"]


            grupo[
                "gp"
            ] += calc["gp"]


            grupo[
                "impuesto"
            ] += calc["impuesto"]


            grupo[
                "total"
            ] += calc["total"]


        return grupos


    # ========================================================
    # CREAR HOJA DE ESTADÍSTICA
    # ========================================================

    def crear_hoja_estadistica(
        nombre_hoja,
        titulo_columna,
        campo
    ):

        ws = wb.create_sheet(
            nombre_hoja
        )


        ws.append([

            titulo_columna,

            "# PO",

            "Venta",

            "Costo",

            "Gross Profit",

            "GP %",

            "Impuestos",

            "Total",
        ])


        estilo_header(ws)


        grupos = agrupar(
            campo
        )


        ordenados = sorted(

            grupos.items(),

            key=lambda x:
                x[1]["venta"],

            reverse=True
        )


        for clave, grupo in ordenados:

            venta = (
                grupo["venta"]
            )

            gp = (
                grupo["gp"]
            )


            gp_pct = (

                gp / venta

                if venta

                else 0

            )


            ws.append([

                clave,

                grupo["cantidad"],

                venta,

                grupo["costo"],

                gp,

                gp_pct,

                grupo["impuesto"],

                grupo["total"],
            ])


        # ----------------------------------------------------
        # FORMATOS
        # ----------------------------------------------------

        for row in range(
            2,
            ws.max_row + 1
        ):

            for col in [
                3,
                4,
                5,
                7,
                8
            ]:

                ws.cell(
                    row,
                    col
                ).number_format = (
                    money_format
                )


            ws.cell(
                row,
                6
            ).number_format = (
                percent_format
            )


        ws.freeze_panes = "A2"


        ajustar_columnas(ws)


        # ----------------------------------------------------
        # GRÁFICO
        # ----------------------------------------------------

        if ws.max_row >= 2:

            chart = BarChart()

            chart.title = (
                f"Venta por "
                f"{titulo_columna}"
            )

            chart.y_axis.title = (
                "Venta"
            )

            chart.x_axis.title = (
                titulo_columna
            )


            data_chart = Reference(

                ws,

                min_col=3,

                min_row=1,

                max_row=ws.max_row
            )


            categorias = Reference(

                ws,

                min_col=1,

                min_row=2,

                max_row=ws.max_row
            )


            chart.add_data(
                data_chart,
                titles_from_data=True
            )


            chart.set_categories(
                categorias
            )


            chart.height = 8
            chart.width = 16


            ws.add_chart(
                chart,
                "J2"
            )


        return ws


    # ========================================================
    # POR CLIENTE
    # ========================================================

    crear_hoja_estadistica(

        "Por Cliente",

        "Cliente",

        "cliente"
    )


    # ========================================================
    # POR FABRICANTE
    # ========================================================

    crear_hoja_estadistica(

        "Por Fabricante",

        "Fabricante",

        "fabricante"
    )


    # ========================================================
    # POR PM
    # ========================================================

    crear_hoja_estadistica(

        "Por PM",

        "Project Manager",

        "pm"
    )


    # ========================================================
    # POR ESTATUS
    # ========================================================

    ws = crear_hoja_estadistica(

        "Por Estatus",

        "Estatus",

        "estatus"
    )


    # --------------------------------------------------------
    # PIE DE ESTATUS
    # --------------------------------------------------------

    if ws.max_row >= 2:

        pie = PieChart()

        pie.title = (
            "Distribución de PO por estatus"
        )


        labels = Reference(

            ws,

            min_col=1,

            min_row=2,

            max_row=ws.max_row
        )


        data_chart = Reference(

            ws,

            min_col=2,

            min_row=1,

            max_row=ws.max_row
        )


        pie.add_data(
            data_chart,
            titles_from_data=True
        )


        pie.set_categories(
            labels
        )


        pie.height = 8
        pie.width = 12


        ws.add_chart(
            pie,
            "J20"
        )


    # ========================================================
    # POR MES
    # ========================================================

    ws = wb.create_sheet(
        "Por Mes"
    )


    ws.append([

        "Mes",

        "# PO",

        "Venta",

        "Costo",

        "Gross Profit",

        "GP %",

        "Impuestos",

        "Total",
    ])


    estilo_header(ws)


    meses = defaultdict(
        lambda: {

            "cantidad": 0,

            "venta": 0.0,

            "costo": 0.0,

            "gp": 0.0,

            "impuesto": 0.0,

            "total": 0.0,
        }
    )


    for po in datos:

        fecha_po = (
            po.get("fecha")
            or ""
        )


        if len(fecha_po) >= 7:

            mes = fecha_po[:7]

        else:

            mes = "Sin fecha"


        calc = calcular(po)


        grupo = meses[mes]


        grupo[
            "cantidad"
        ] += 1


        grupo[
            "venta"
        ] += calc["venta"]


        grupo[
            "costo"
        ] += calc["costo"]


        grupo[
            "gp"
        ] += calc["gp"]


        grupo[
            "impuesto"
        ] += calc["impuesto"]


        grupo[
            "total"
        ] += calc["total"]


    # --------------------------------------------------------
    # Orden cronológico
    # --------------------------------------------------------

    meses_ordenados = sorted(

        meses.items(),

        key=lambda x:
            (
                x[0] == "Sin fecha",
                x[0]
            )
    )


    for mes, grupo in meses_ordenados:

        venta = grupo["venta"]

        gp = grupo["gp"]


        gp_pct = (

            gp / venta

            if venta

            else 0

        )


        ws.append([

            mes,

            grupo["cantidad"],

            venta,

            grupo["costo"],

            gp,

            gp_pct,

            grupo["impuesto"],

            grupo["total"],
        ])


    for row in range(
        2,
        ws.max_row + 1
    ):

        for col in [
            3,
            4,
            5,
            7,
            8
        ]:

            ws.cell(
                row,
                col
            ).number_format = (
                money_format
            )


        ws.cell(
            row,
            6
        ).number_format = (
            percent_format
        )


    ajustar_columnas(ws)


    # --------------------------------------------------------
    # GRÁFICO MENSUAL
    # --------------------------------------------------------

    if ws.max_row >= 2:

        chart = LineChart()

        chart.title = (
            "Evolución mensual"
        )

        chart.y_axis.title = (
            "Valor"
        )

        chart.x_axis.title = (
            "Mes"
        )


        data_chart = Reference(

            ws,

            min_col=3,

            max_col=5,

            min_row=1,

            max_row=ws.max_row
        )


        categorias = Reference(

            ws,

            min_col=1,

            min_row=2,

            max_row=ws.max_row
        )


        chart.add_data(
            data_chart,
            titles_from_data=True
        )


        chart.set_categories(
            categorias
        )


        chart.height = 9
        chart.width = 18


        ws.add_chart(
            chart,
            "J2"
        )


    # ========================================================
    # GUARDAR EN MEMORIA
    # ========================================================

    buffer = BytesIO()


    wb.save(
        buffer
    )


    buffer.seek(0)


    fecha_archivo = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )


    nombre_archivo = (
        f"estadisticas_po_"
        f"{fecha_archivo}.xlsx"
    )


    return StreamingResponse(

        buffer,

        media_type=(
            "application/"
            "vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),

        headers={

            "Content-Disposition":
                (
                    f'attachment; '
                    f'filename="{nombre_archivo}"'
                )
        }
    )


# ============================================================
# EXPORTAR ESTADÍSTICAS A EXCEL
# ============================================================

@app.get("/api/export/statistics")
def exportar_estadisticas(

    fecha_desde: str = "",
    fecha_hasta: str = "",

    cliente: str = "",
    fabricante: str = "",
    pm: str = "",
    estatus: str = "",

    buscar: str = "",
):

    conn = get_db()

    try:

        # ====================================================
        # QUERY
        # ====================================================

        sql = """
            SELECT
                po.*
            FROM purchase_orders po
            WHERE 1 = 1
        """

        parametros = []


        # ----------------------------------------------------
        # FECHAS
        # ----------------------------------------------------

        if fecha_desde:

            sql += """
                AND po.fecha >= ?
            """

            parametros.append(
                fecha_desde
            )


        if fecha_hasta:

            sql += """
                AND po.fecha <= ?
            """

            parametros.append(
                fecha_hasta
            )


        # ----------------------------------------------------
        # CLIENTE
        # ----------------------------------------------------

        if cliente:

            sql += """
                AND po.cliente = ?
            """

            parametros.append(
                cliente
            )


        # ----------------------------------------------------
        # FABRICANTE
        # ----------------------------------------------------

        if fabricante:

            sql += """
                AND po.fabricante = ?
            """

            parametros.append(
                fabricante
            )


        # ----------------------------------------------------
        # PM
        # ----------------------------------------------------

        if pm:

            sql += """
                AND po.pm = ?
            """

            parametros.append(
                pm
            )


        # ----------------------------------------------------
        # ESTATUS
        # ----------------------------------------------------

        if estatus:

            sql += """
                AND po.estatus = ?
            """

            parametros.append(
                estatus
            )


        # ----------------------------------------------------
        # BUSCADOR GENERAL
        # ----------------------------------------------------

        if buscar:

            patron = (
                f"%{buscar}%"
            )

            sql += """
                AND (
                    po.cliente LIKE ?
                    OR po.po_cliente LIKE ?
                    OR po.gpmid LIKE ?
                    OR po.asunto LIKE ?
                    OR po.fabricante LIKE ?
                    OR po.pm LIKE ?
                    OR po.estatus LIKE ?
                    OR po.nombre_archivo LIKE ?
                )
            """

            parametros.extend(
                [patron] * 8
            )


        sql += """
            ORDER BY
                po.fecha DESC,
                po.id DESC
        """


        rows = conn.execute(
            sql,
            parametros
        ).fetchall()


    finally:

        conn.close()


    datos = [
        dict(row)
        for row in rows
    ]


    # ========================================================
    # FUNCIONES FINANCIERAS
    # ========================================================

    def numero(valor):

        try:

            if valor is None:
                return 0.0

            return float(valor)

        except (
            ValueError,
            TypeError
        ):

            return 0.0


    def calcular(po):

        venta = numero(
            po.get("valor_po")
        )

        gp_porcentaje = numero(
            po.get("gp_porcentaje")
        )

        impuesto_porcentaje = numero(
            po.get("impuesto_porcentaje")
        )


        gp = (
            venta
            *
            gp_porcentaje
            /
            100
        )


        costo = (
            venta
            -
            gp
        )


        impuesto = (
            venta
            *
            impuesto_porcentaje
            /
            100
        )


        total = (
            venta
            +
            impuesto
        )


        return {

            "venta": venta,

            "costo": costo,

            "gp": gp,

            "gp_porcentaje":
                gp_porcentaje,

            "impuesto":
                impuesto,

            "total":
                total,
        }


    # ========================================================
    # CREAR WORKBOOK
    # ========================================================

    wb = Workbook()


    # ========================================================
    # ESTILOS
    # ========================================================

    fill_header = PatternFill(
        "solid",
        fgColor="1F4E78"
    )


    fill_title = PatternFill(
        "solid",
        fgColor="D9EAF7"
    )


    font_header = Font(
        color="FFFFFF",
        bold=True
    )


    font_title = Font(
        bold=True,
        size=14
    )


    font_bold = Font(
        bold=True
    )


    border = Border(

        bottom=Side(
            style="thin",
            color="D9D9D9"
        )
    )


    money_format = (
        '#,##0.00'
    )


    percent_format = (
        '0.00%'
    )


    # ========================================================
    # UTILIDADES EXCEL
    # ========================================================

    def estilo_header(ws):

        for cell in ws[1]:

            cell.fill = fill_header
            cell.font = font_header

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center"
            )


    def ajustar_columnas(ws):

        for column_cells in ws.columns:

            max_length = 0

            letra = (
                column_cells[0]
                .column_letter
            )


            for cell in column_cells:

                try:

                    longitud = len(
                        str(
                            cell.value
                            if cell.value is not None
                            else ""
                        )
                    )

                    max_length = max(
                        max_length,
                        longitud
                    )

                except Exception:

                    pass


            ws.column_dimensions[
                letra
            ].width = min(
                max_length + 3,
                45
            )


    # ========================================================
    # CALCULAR TOTALES
    # ========================================================

    total_venta = 0.0
    total_costo = 0.0
    total_gp = 0.0
    total_impuesto = 0.0
    total_general = 0.0


    for po in datos:

        calc = calcular(po)

        total_venta += (
            calc["venta"]
        )

        total_costo += (
            calc["costo"]
        )

        total_gp += (
            calc["gp"]
        )

        total_impuesto += (
            calc["impuesto"]
        )

        total_general += (
            calc["total"]
        )


    if total_venta:

        gp_consolidado = (
            total_gp
            /
            total_venta
        )

    else:

        gp_consolidado = 0


    # ========================================================
    # HOJA 1 - RESUMEN
    # ========================================================

    ws = wb.active

    ws.title = "Resumen"


    ws["A1"] = (
        "Reporte de Purchase Orders"
    )

    ws["A1"].font = Font(
        bold=True,
        size=18
    )


    ws["A3"] = "Fecha generación"

    ws["B3"] = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


    ws["A5"] = "Cantidad de PO"
    ws["B5"] = len(datos)


    ws["A6"] = "Venta"
    ws["B6"] = total_venta


    ws["A7"] = "Costo"
    ws["B7"] = total_costo


    ws["A8"] = "Gross Profit"
    ws["B8"] = total_gp


    ws["A9"] = "GP %"
    ws["B9"] = gp_consolidado


    ws["A10"] = "Impuestos"
    ws["B10"] = total_impuesto


    ws["A11"] = "Total con impuestos"
    ws["B11"] = total_general


    for row in range(
        5,
        12
    ):

        ws[
            f"A{row}"
        ].font = font_bold


    for row in [
        6,
        7,
        8,
        10,
        11
    ]:

        ws[
            f"B{row}"
        ].number_format = (
            money_format
        )


    ws["B9"].number_format = (
        percent_format
    )


    # --------------------------------------------------------
    # FILTROS UTILIZADOS
    # --------------------------------------------------------

    ws["D3"] = "Filtros aplicados"
    ws["D3"].font = font_title


    filtros = [

        (
            "Fecha desde",
            fecha_desde or "Todas"
        ),

        (
            "Fecha hasta",
            fecha_hasta or "Todas"
        ),

        (
            "Cliente",
            cliente or "Todos"
        ),

        (
            "Fabricante",
            fabricante or "Todos"
        ),

        (
            "Project Manager",
            pm or "Todos"
        ),

        (
            "Estatus",
            estatus or "Todos"
        ),

        (
            "Buscar",
            buscar or "—"
        ),
    ]


    fila = 4


    for nombre, valor in filtros:

        ws.cell(
            fila,
            4,
            nombre
        ).font = font_bold

        ws.cell(
            fila,
            5,
            valor
        )

        fila += 1


    ajustar_columnas(ws)


    # ========================================================
    # HOJA 2 - DETALLE PO
    # ========================================================

    ws = wb.create_sheet(
        "Detalle PO"
    )


    headers = [

        "Cliente",
        "PO Cliente",
        "GPMID",
        "Asunto",
        "Fecha",
        "Fabricante",
        "Project Manager",
        "Estatus",

        "Moneda",

        "Venta",
        "GP %",
        "Gross Profit",
        "Costo",

        "Impuesto",
        "Impuesto %",
        "Valor Impuesto",

        "Total",

        "Archivo",
    ]


    ws.append(
        headers
    )


    estilo_header(ws)


    for po in datos:

        calc = calcular(po)


        ws.append([

            po.get("cliente") or "",

            po.get("po_cliente") or "",

            po.get("gpmid") or "",

            po.get("asunto") or "",

            po.get("fecha") or "",

            po.get("fabricante") or "",

            po.get("pm") or "",

            po.get("estatus") or "",

            po.get("moneda") or "",

            calc["venta"],

            calc["gp_porcentaje"] / 100,

            calc["gp"],

            calc["costo"],

            po.get(
                "impuesto_nombre"
            ) or "",

            numero(
                po.get(
                    "impuesto_porcentaje"
                )
            ) / 100,

            calc["impuesto"],

            calc["total"],

            po.get(
                "nombre_archivo"
            ) or "",
        ])


    for row in range(
        2,
        ws.max_row + 1
    ):

        for col in [
            10,
            12,
            13,
            16,
            17
        ]:

            ws.cell(
                row,
                col
            ).number_format = (
                money_format
            )


        ws.cell(
            row,
            11
        ).number_format = (
            percent_format
        )


        ws.cell(
            row,
            15
        ).number_format = (
            percent_format
        )


    ws.freeze_panes = "A2"

    ws.auto_filter.ref = (
        ws.dimensions
    )


    ajustar_columnas(ws)


    # ========================================================
    # FUNCIÓN DE AGRUPACIÓN
    # ========================================================

    def agrupar(
        campo,
        valor_vacio="Sin definir"
    ):

        grupos = defaultdict(
            lambda: {

                "cantidad": 0,

                "venta": 0.0,

                "costo": 0.0,

                "gp": 0.0,

                "impuesto": 0.0,

                "total": 0.0,
            }
        )


        for po in datos:

            clave = (
                po.get(campo)
                or
                valor_vacio
            )


            calc = calcular(po)


            grupo = grupos[
                str(clave)
            ]


            grupo[
                "cantidad"
            ] += 1


            grupo[
                "venta"
            ] += calc["venta"]


            grupo[
                "costo"
            ] += calc["costo"]


            grupo[
                "gp"
            ] += calc["gp"]


            grupo[
                "impuesto"
            ] += calc["impuesto"]


            grupo[
                "total"
            ] += calc["total"]


        return grupos


    # ========================================================
    # CREAR HOJA DE ESTADÍSTICA
    # ========================================================

    def crear_hoja_estadistica(
        nombre_hoja,
        titulo_columna,
        campo
    ):

        ws = wb.create_sheet(
            nombre_hoja
        )


        ws.append([

            titulo_columna,

            "# PO",

            "Venta",

            "Costo",

            "Gross Profit",

            "GP %",

            "Impuestos",

            "Total",
        ])


        estilo_header(ws)


        grupos = agrupar(
            campo
        )


        ordenados = sorted(

            grupos.items(),

            key=lambda x:
                x[1]["venta"],

            reverse=True
        )


        for clave, grupo in ordenados:

            venta = (
                grupo["venta"]
            )

            gp = (
                grupo["gp"]
            )


            gp_pct = (

                gp / venta

                if venta

                else 0

            )


            ws.append([

                clave,

                grupo["cantidad"],

                venta,

                grupo["costo"],

                gp,

                gp_pct,

                grupo["impuesto"],

                grupo["total"],
            ])


        # ----------------------------------------------------
        # FORMATOS
        # ----------------------------------------------------

        for row in range(
            2,
            ws.max_row + 1
        ):

            for col in [
                3,
                4,
                5,
                7,
                8
            ]:

                ws.cell(
                    row,
                    col
                ).number_format = (
                    money_format
                )


            ws.cell(
                row,
                6
            ).number_format = (
                percent_format
            )


        ws.freeze_panes = "A2"


        ajustar_columnas(ws)


        # ----------------------------------------------------
        # GRÁFICO
        # ----------------------------------------------------

        if ws.max_row >= 2:

            chart = BarChart()

            chart.title = (
                f"Venta por "
                f"{titulo_columna}"
            )

            chart.y_axis.title = (
                "Venta"
            )

            chart.x_axis.title = (
                titulo_columna
            )


            data_chart = Reference(

                ws,

                min_col=3,

                min_row=1,

                max_row=ws.max_row
            )


            categorias = Reference(

                ws,

                min_col=1,

                min_row=2,

                max_row=ws.max_row
            )


            chart.add_data(
                data_chart,
                titles_from_data=True
            )


            chart.set_categories(
                categorias
            )


            chart.height = 8
            chart.width = 16


            ws.add_chart(
                chart,
                "J2"
            )


        return ws


    # ========================================================
    # POR CLIENTE
    # ========================================================

    crear_hoja_estadistica(

        "Por Cliente",

        "Cliente",

        "cliente"
    )


    # ========================================================
    # POR FABRICANTE
    # ========================================================

    crear_hoja_estadistica(

        "Por Fabricante",

        "Fabricante",

        "fabricante"
    )


    # ========================================================
    # POR PM
    # ========================================================

    crear_hoja_estadistica(

        "Por PM",

        "Project Manager",

        "pm"
    )


    # ========================================================
    # POR ESTATUS
    # ========================================================

    ws = crear_hoja_estadistica(

        "Por Estatus",

        "Estatus",

        "estatus"
    )


    # --------------------------------------------------------
    # PIE DE ESTATUS
    # --------------------------------------------------------

    if ws.max_row >= 2:

        pie = PieChart()

        pie.title = (
            "Distribución de PO por estatus"
        )


        labels = Reference(

            ws,

            min_col=1,

            min_row=2,

            max_row=ws.max_row
        )


        data_chart = Reference(

            ws,

            min_col=2,

            min_row=1,

            max_row=ws.max_row
        )


        pie.add_data(
            data_chart,
            titles_from_data=True
        )


        pie.set_categories(
            labels
        )


        pie.height = 8
        pie.width = 12


        ws.add_chart(
            pie,
            "J20"
        )


    # ========================================================
    # POR MES
    # ========================================================

    ws = wb.create_sheet(
        "Por Mes"
    )


    ws.append([

        "Mes",

        "# PO",

        "Venta",

        "Costo",

        "Gross Profit",

        "GP %",

        "Impuestos",

        "Total",
    ])


    estilo_header(ws)


    meses = defaultdict(
        lambda: {

            "cantidad": 0,

            "venta": 0.0,

            "costo": 0.0,

            "gp": 0.0,

            "impuesto": 0.0,

            "total": 0.0,
        }
    )


    for po in datos:

        fecha_po = (
            po.get("fecha")
            or ""
        )


        if len(fecha_po) >= 7:

            mes = fecha_po[:7]

        else:

            mes = "Sin fecha"


        calc = calcular(po)


        grupo = meses[mes]


        grupo[
            "cantidad"
        ] += 1


        grupo[
            "venta"
        ] += calc["venta"]


        grupo[
            "costo"
        ] += calc["costo"]


        grupo[
            "gp"
        ] += calc["gp"]


        grupo[
            "impuesto"
        ] += calc["impuesto"]


        grupo[
            "total"
        ] += calc["total"]


    # --------------------------------------------------------
    # Orden cronológico
    # --------------------------------------------------------

    meses_ordenados = sorted(

        meses.items(),

        key=lambda x:
            (
                x[0] == "Sin fecha",
                x[0]
            )
    )


    for mes, grupo in meses_ordenados:

        venta = grupo["venta"]

        gp = grupo["gp"]


        gp_pct = (

            gp / venta

            if venta

            else 0

        )


        ws.append([

            mes,

            grupo["cantidad"],

            venta,

            grupo["costo"],

            gp,

            gp_pct,

            grupo["impuesto"],

            grupo["total"],
        ])


    for row in range(
        2,
        ws.max_row + 1
    ):

        for col in [
            3,
            4,
            5,
            7,
            8
        ]:

            ws.cell(
                row,
                col
            ).number_format = (
                money_format
            )


        ws.cell(
            row,
            6
        ).number_format = (
            percent_format
        )


    ajustar_columnas(ws)


    # --------------------------------------------------------
    # GRÁFICO MENSUAL
    # --------------------------------------------------------

    if ws.max_row >= 2:

        chart = LineChart()

        chart.title = (
            "Evolución mensual"
        )

        chart.y_axis.title = (
            "Valor"
        )

        chart.x_axis.title = (
            "Mes"
        )


        data_chart = Reference(

            ws,

            min_col=3,

            max_col=5,

            min_row=1,

            max_row=ws.max_row
        )


        categorias = Reference(

            ws,

            min_col=1,

            min_row=2,

            max_row=ws.max_row
        )


        chart.add_data(
            data_chart,
            titles_from_data=True
        )


        chart.set_categories(
            categorias
        )


        chart.height = 9
        chart.width = 18


        ws.add_chart(
            chart,
            "J2"
        )


    # ========================================================
    # GUARDAR EN MEMORIA
    # ========================================================

    buffer = BytesIO()


    wb.save(
        buffer
    )


    buffer.seek(0)


    fecha_archivo = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )


    nombre_archivo = (
        f"estadisticas_po_"
        f"{fecha_archivo}.xlsx"
    )


    return StreamingResponse(

        buffer,

        media_type=(
            "application/"
            "vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),

        headers={

            "Content-Disposition":
                (
                    f'attachment; '
                    f'filename="{nombre_archivo}"'
                )
        }
    )

# ============================================================
# FRONTEND
#
# IMPORTANTE:
# debe quedar AL FINAL porque "/" captura las rutas estáticas.
# ============================================================

@app.get(
    "/api/quotations/{quotation_id}/export"
)
def exportar_cotizacion_excel(
    quotation_id: int
):

    cotizacion = obtener_cotizacion_completa(
        quotation_id
    )

    conn = get_db()

    try:

        settings_row = conn.execute(
            """
            SELECT *
            FROM quotation_settings
            WHERE id = 1
            """
        ).fetchone()

        cliente_row = conn.execute(
            """
            SELECT *
            FROM clients
            WHERE id = ?
            """,
            (
                cotizacion[
                    "client_id"
                ],
            )
        ).fetchone()

    finally:

        conn.close()

    settings = (
        dict(settings_row)
        if settings_row
        else {}
    )

    cliente = (
        dict(cliente_row)
        if cliente_row
        else {}
    )

    output = generar_excel_cotizacion(
        cotizacion,
        settings,
        cliente,
    )

    filename = (
        f'Cotizacion_'
        f'{cotizacion["quotation_number"]}_'
        f'v{cotizacion["version"]}.xlsx'
    )

    return StreamingResponse(
        output,
        media_type=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        },
    )

app.mount(
    "/",
    StaticFiles(
        directory=STATIC_DIR,
        html=True
    ),
    name="static"
)