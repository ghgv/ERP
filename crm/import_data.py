import csv
import sqlite3
from datetime import datetime
from pathlib import Path


DB = "crm.db"
FILE = "Followup.csv"


def clean(value):
    if value is None:
        return None

    value = value.strip()
    return value if value else None


def parse_date(value):

    value = clean(value)

    if not value:
        return None

    # Tus fechas son DD/MM/YYYY
    formatos = [
        "%d/%m/%Y",
        "%Y-%m-%d",
    ]

    for formato in formatos:
        try:
            fecha = datetime.strptime(
                value,
                formato
            )

            return fecha.strftime("%Y-%m-%d")

        except ValueError:
            pass

    print(
        f"WARNING: fecha no reconocida: {value}"
    )

    return None


def get_client(conn, nombre, pais):

    nombre = clean(nombre)
    pais = clean(pais)

    if not nombre:
        return None

    nombre = nombre.strip()

    row = conn.execute(
        """
        SELECT id
        FROM clients
        WHERE LOWER(TRIM(nombre)) = LOWER(?)
          AND LOWER(TRIM(COALESCE(pais, '')))
              = LOWER(COALESCE(?, ''))
        """,
        (
            nombre,
            pais
        )
    ).fetchone()

    if row:
        return row[0]

    cursor = conn.execute(
        """
        INSERT INTO clients (
            nombre,
            pais
        )
        VALUES (?, ?)
        """,
        (
            nombre,
            pais
        )
    )

    return cursor.lastrowid


def issue_exists(
    conn,
    client_id,
    titulo
):

    row = conn.execute(
        """
        SELECT id
        FROM issues
        WHERE client_id = ?
          AND LOWER(TRIM(titulo))
              = LOWER(TRIM(?))
        """,
        (
            client_id,
            titulo
        )
    ).fetchone()

    if row:
        return row[0]

    return None


def main():

    # =========================================================
    # VERIFICAR ARCHIVO
    # =========================================================

    if not Path(FILE).exists():

        print(
            f"No existe el archivo: {FILE}"
        )

        return

    # =========================================================
    # ABRIR BASE DE DATOS
    # =========================================================

    conn = sqlite3.connect(DB)

    conn.execute(
        "PRAGMA foreign_keys = ON"
    )

    nuevos_issues = 0
    omitidos = 0
    actualizaciones = 0

    # =========================================================
    # ABRIR CSV
    # =========================================================

    with open(
        FILE,
        "r",
        encoding="cp1252",
        newline=""
    ) as f:

        # -----------------------------------------------------
        # Detectar delimitador
        # -----------------------------------------------------

        sample = f.read(8192)
        f.seek(0)

        try:

            dialect = csv.Sniffer().sniff(
                sample,
                delimiters=",;\t"
            )

        except csv.Error:

            print(
                "No fue posible detectar "
                "el separador del CSV."
            )

            conn.close()
            return

        print(
            "Separador detectado:",
            repr(dialect.delimiter)
        )

        # -----------------------------------------------------
        # Crear lector
        # -----------------------------------------------------

        reader = csv.DictReader(
            f,
            dialect=dialect
        )

        if not reader.fieldnames:

            print(
                "El CSV no tiene encabezados."
            )

            conn.close()
            return

        # -----------------------------------------------------
        # Limpiar nombres de columnas
        # -----------------------------------------------------

        reader.fieldnames = [
            name.strip()
            if name
            else name
            for name in reader.fieldnames
        ]

        print(
            "\nColumnas detectadas:"
        )

        for name in reader.fieldnames:
            print(
                f"  {repr(name)}"
            )

        # -----------------------------------------------------
        # Verificar columnas fundamentales
        # -----------------------------------------------------

        requeridas = {
            "Client",
            "Pais",
            "Issue",
            "Estatus",
            "Criticidad"
        }

        faltantes = (
            requeridas -
            set(reader.fieldnames)
        )

        if faltantes:

            print(
                "\nERROR: faltan columnas:"
            )

            for columna in faltantes:
                print(
                    "  -",
                    columna
                )

            conn.close()
            return

        print(
            "\nIniciando importación...\n"
        )

        # =====================================================
        # RECORRER CSV
        # =====================================================

        for numero, row in enumerate(
            reader,
            start=2
        ):

            # Limpiar también nombres de keys
            row = {
                (
                    key.strip()
                    if key
                    else key
                ): value
                for key, value
                in row.items()
            }

            cliente = clean(
                row.get("Client")
            )

            pais = clean(
                row.get("Pais")
            )

            titulo = clean(
                row.get("Issue")
            )

            # -------------------------------------------------
            # Registro incompleto
            # -------------------------------------------------

            if not cliente or not titulo:

                print(
                    f"Línea {numero}: "
                    f"registro ignorado "
                    f"({cliente}, {titulo})"
                )

                omitidos += 1
                continue

            # -------------------------------------------------
            # Cliente
            # -------------------------------------------------

            client_id = get_client(
                conn,
                cliente,
                pais
            )

            # -------------------------------------------------
            # Evitar duplicados
            # -------------------------------------------------

            existente = issue_exists(
                conn,
                client_id,
                titulo
            )

            if existente:

                print(
                    f"YA EXISTE: "
                    f"{cliente} / {titulo}"
                )

                omitidos += 1
                continue

            # -------------------------------------------------
            # Fecha
            # -------------------------------------------------

            fecha = parse_date(
                row.get("Actualizacion")
            )

            now = datetime.now().isoformat(
                timespec="seconds"
            )

            # -------------------------------------------------
            # INSERT ISSUE
            # -------------------------------------------------

            cursor = conn.execute(
                """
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
                """,
                (
                    client_id,

                    titulo,

                    clean(
                        row.get("Estatus")
                    ) or "Abierto",

                    clean(
                        row.get("Criticidad")
                    ) or "Media",

                    fecha,

                    clean(
                        row.get("Pre-sales")
                    ),

                    clean(
                        row.get(
                            "Project manager"
                        )
                    ),

                    clean(
                        row.get("Marca")
                    ),

                    clean(
                        row.get("AM Fab.")
                    ),

                    clean(
                        row.get(
                            "Peer en cliente"
                        )
                    ),

                    now
                )
            )

            issue_id = cursor.lastrowid

            nuevos_issues += 1

            # =================================================
            # COMENTARIOS -> UPDATE INICIAL
            # =================================================

            comentario = clean(
                row.get("Comentarios")
            )

            autor = clean(
                row.get("AI")
            )

            if comentario:

                update_date = (
                    fecha
                    if fecha
                    else now
                )

                conn.execute(
                    """
                    INSERT INTO updates (
                        issue_id,
                        fecha,
                        comentario,
                        autor,
                        created_at
                    )
                    VALUES (
                        ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        issue_id,
                        update_date,
                        comentario,
                        autor,
                        now
                    )
                )

                actualizaciones += 1

            print(
                f"OK: "
                f"{cliente} / {titulo}"
            )

    # =========================================================
    # GUARDAR
    # =========================================================

    conn.commit()
    conn.close()

    # =========================================================
    # RESUMEN
    # =========================================================

    print()
    print("=" * 60)
    print("IMPORTACIÓN TERMINADA")
    print("=" * 60)

    print(
        "Issues nuevos      :",
        nuevos_issues
    )

    print(
        "Updates creados    :",
        actualizaciones
    )

    print(
        "Registros omitidos :",
        omitidos
    )


if __name__ == "__main__":
    main()