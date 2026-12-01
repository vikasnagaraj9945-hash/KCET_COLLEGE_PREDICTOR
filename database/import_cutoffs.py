import csv
import sys
import os

# =========================================================
# PROJECT PATH
# =========================================================

PROJECT_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

sys.path.insert(0, PROJECT_DIR)

from database import get_connection


# =========================================================
# CSV FILE
# =========================================================

CSV_FILE = os.path.join(
    PROJECT_DIR,
    "database",
    "cutoff_data.csv"
)


# =========================================================
# IMPORT DATA
# =========================================================

connection = None
cursor = None

try:

    connection = get_connection()
    cursor = connection.cursor()

    with open(
        CSV_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        count = 0

        for row in reader:

            sql = """
            INSERT INTO cutoffs
            (
                college_code,
                college_name,
                branch,
                category,
                round,
                cutoff_rank,
                district,
                year
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            values = (
                row["college_code"].strip(),
                row["college_name"].strip(),
                row["branch"].strip(),
                row["category"].strip(),
                int(row["round"]),
                int(row["cutoff_rank"]),
                row["district"].strip(),
                int(row["year"])
            )

            cursor.execute(sql, values)

            count += 1

    connection.commit()

    print()
    print("========================================")
    print(" SUCCESS: CUTOFF DATA IMPORTED")
    print("========================================")
    print(f"Total records imported: {count}")
    print("========================================")


except Exception as e:

    if connection:
        connection.rollback()

    print()
    print("ERROR:", e)


finally:

    if cursor:
        cursor.close()

    if connection:
        connection.close()