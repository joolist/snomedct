import pandas as pd
from dotenv import load_dotenv
import os
from neo4j import GraphDatabase

load_dotenv(override=True)

neo4j_config = {
    "uri"       : os.getenv("NEO4J_URI"),
    "user"      : os.getenv("NEO4J_USER"),
    "password"  : os.getenv("NEO4J_USER_PASSWORD"),
    "database"  : os.getenv("NEO4J_DATABASE")
}

excel_file = "./xls/SNOMED_CT_58_Meta_Definitions.xlsx"

df = pd.read_excel(excel_file, sheet_name="ForLoading", header=3, index_col=0)

# 1. NaN을 None(Neo4j null)으로 변환 & 문자열 앞뒤 공백 제거
df = df.where(pd.notnull(df), None)
df["snometa_name"] = df["snometa_name"].astype(str).str.strip()

print("DataFrame shape:", df.shape)
rows = df.to_dict(orient="records")

update_query = """
    UNWIND $rows AS row
    MERGE (n:snometa {snometa_name: row.snometa_name})
    SET n.toplevel_hierarchy = row.toplevel_hierarchy,
        n.Korean_name = row.Korean_name,
        n.node_cnt = row.node_cnt,
        n.Korean_definition = row.Korean_definition,
        n.English_definition = row.English_definition,
        n.isa_subumers = row.isa_subumers
    RETURN count(n) AS updated_count
"""

def update_metanodes(tx, rows):
    result = tx.run(update_query, rows=rows)
    return result.single()["updated_count"]

with GraphDatabase.driver(neo4j_config["uri"], auth=(neo4j_config["user"], neo4j_config["password"])) as driver:
    with driver.session(database=neo4j_config["database"]) as session:
        try:
            count = session.execute_write(update_metanodes, rows)
            print(f"Update completed successfully. Total processed: {count}")
        except Exception as e:
            print(f"An error occurred: {e}")