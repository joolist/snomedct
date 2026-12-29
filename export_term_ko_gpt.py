"""Neo4j의 Concept.term_ko_gpt를 TSV로 내보낸다. DB는 읽기만 한다."""
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase, RoutingControl

BASE_DIR = Path(__file__).resolve().parent
OUT_FILE = BASE_DIR / "tsv" / "neo4j_ko_gpt_terms.tsv"

QUERY = """
MATCH (c:Concept)
WHERE c.term_ko_gpt IS NOT NULL
RETURN c.conceptId AS conceptId, c.term AS term, c.term_ko_gpt AS term_ko_gpt
ORDER BY conceptId
"""

load_dotenv(BASE_DIR / ".env", override=True)
auth = (os.getenv("NEO4J_USER"), os.getenv("NEO4J_USER_PASSWORD"))
with GraphDatabase.driver(os.getenv("NEO4J_URI"), auth=auth) as driver:
    records, _, keys = driver.execute_query(
        QUERY, database_=os.getenv("NEO4J_DATABASE"), routing_=RoutingControl.READ
    )

df = pd.DataFrame([r.values() for r in records], columns=keys)

# 임시 파일에 쓴 뒤 교체하여, 중간에 실패해도 기존 백업이 손상되지 않게 한다.
tmp_file = OUT_FILE.with_suffix(".tmp")
df.to_csv(tmp_file, sep="\t", index=False, encoding="utf-8")

# 다시 읽어 DB에서 가져온 내용과 같은지 확인한다.
check = pd.read_csv(tmp_file, sep="\t", dtype=str, keep_default_na=False)
if not check.equals(df.astype(str)):
    raise SystemExit(f"검증 실패: 저장한 내용이 DB와 다릅니다. ({tmp_file})")
tmp_file.replace(OUT_FILE)
print(f"내보내기 및 검증 완료: {len(df):,}건 -> {OUT_FILE}")
