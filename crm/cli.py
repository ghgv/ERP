import sqlite3

DB = "crm.db"

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

print(f"SQLite conectado a {DB}")
print("Escribe SQL, .tables, .schema, .help o 'exit' para salir.\n")

while True:

    sql = input("sqlite> ").strip()

    if sql.lower() in ("exit", "quit"):
        break

    if not sql:
        continue

    # ==========================================
    # Comandos especiales
    # ==========================================

    if sql == ".help":
        print("""
Comandos disponibles:

.tables              Lista las tablas
.schema              Muestra todo el esquema
.schema TABLA        Muestra el esquema de una tabla
.databases            Muestra la base de datos conectada
.help                 Muestra esta ayuda
exit / quit           Salir

También puedes ejecutar SQL normal:

SELECT * FROM issues;
PRAGMA table_info(issues);
""")
        continue

    if sql == ".tables":

        cursor = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)

        tables = cursor.fetchall()

        if not tables:
            print("No hay tablas.\n")
        else:
            print()
            for table in tables:
                print(table["name"])
            print()

        continue

    if sql.startswith(".schema"):

        parts = sql.split(maxsplit=1)

        if len(parts) == 1:

            cursor = conn.execute("""
                SELECT sql
                FROM sqlite_master
                WHERE sql IS NOT NULL
                ORDER BY type, name
            """)

        else:

            table = parts[1]

            cursor = conn.execute("""
                SELECT sql
                FROM sqlite_master
                WHERE name = ?
            """, (table,))

        rows = cursor.fetchall()

        print()

        if not rows:
            print("No se encontró el objeto.")
        else:
            for row in rows:
                print(row["sql"] + ";")

        print()
        continue

    if sql == ".databases":

        cursor = conn.execute("PRAGMA database_list")

        for row in cursor.fetchall():
            print(
                f"{row['seq']} | {row['name']} | {row['file']}"
            )

        print()
        continue

    # ==========================================
    # SQL normal
    # ==========================================

    try:

        cursor = conn.execute(sql)

        # SELECT / PRAGMA
        if cursor.description:

            columns = [
                col[0]
                for col in cursor.description
            ]

            rows = cursor.fetchall()

            widths = []

            for i, column in enumerate(columns):

                max_data = max(
                    [
                        len(str(row[i]))
                        if row[i] is not None
                        else 4
                        for row in rows
                    ],
                    default=0
                )

                widths.append(
                    max(len(column), max_data)
                )

            print()

            print(
                " | ".join(
                    column.ljust(widths[i])
                    for i, column in enumerate(columns)
                )
            )

            print(
                "-+-".join(
                    "-" * width
                    for width in widths
                )
            )

            for row in rows:

                print(
                    " | ".join(
                        (
                            str(row[i])
                            if row[i] is not None
                            else "NULL"
                        ).ljust(widths[i])

                        for i in range(len(columns))
                    )
                )

            print(f"\n{len(rows)} fila(s)\n")

        # INSERT / UPDATE / DELETE
        else:

            conn.commit()

            print(
                f"{cursor.rowcount} fila(s) afectada(s)\n"
            )

    except Exception as e:

        print(f"ERROR: {e}\n")


conn.close()