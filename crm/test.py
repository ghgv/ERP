import csv

with open(
    "Followup.csv",
    encoding="utf-8-sig",
    newline=""
) as f:

    reader = csv.DictReader(f)

    print("COLUMNAS:")
    print(reader.fieldnames)

    print("\nPRIMER REGISTRO:")
    row = next(reader)

    for key, value in row.items():
        print(f"{key}: {value}")