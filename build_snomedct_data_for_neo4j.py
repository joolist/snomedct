import csv
import re
import pandas as pd

# 1. 입력 파일 경로 설정 (다운로드하신 파일명/날짜에 맞게 수정하세요)
concept_file    =    ".\\tsv\\sct2_Concept_Snapshot_INT_20260501.txt"
desc_file           = ".\\tsv\\sct2_Description_Snapshot-en_INT_20260501.txt"
rel_file            = ".\\tsv\\sct2_Relationship_Snapshot_INT_20260501.txt"
neo4j_concept       = ".\\tsv\\neo4j_concepts.tsv"
neo4j_relationships = ".\\tsv\\neo4j_relationships.tsv"

print("1/3. Concept 및 Description(FSN + 동의어) 로딩 중...")
concepts = pd.read_csv(concept_file, sep="\t", dtype=str)
active_concepts = concepts[concepts["active"] == "1"][["id", "moduleId", "definitionStatusId"]].copy()

descs = pd.read_csv(desc_file, sep="\t", dtype=str, quoting=csv.QUOTE_NONE, keep_default_na=False)
active_descs = descs[descs["active"] == "1"].copy()

# FSN (공식 대표명)
fsn = (
    active_descs[(active_descs["typeId"] == "900000000000003001") & (active_descs["term"] != "")][["conceptId", "term"]]
    .drop_duplicates(subset=["conceptId"])
)

# Synonym (동의어 배열용)
syns = active_descs[active_descs["typeId"] == "900000000000013009"][["conceptId", "term"]].drop_duplicates().copy()
syns["term"] = syns["term"].astype(str).str.replace("|", "/", regex=False)
syn_grouped = syns.groupby("conceptId")["term"].apply(lambda x: "|".join(x)).reset_index()
syn_grouped.columns = ["conceptId", "synonyms"]
print(syn_grouped.head(10))
exit

nodes = pd.merge(active_concepts, fsn, left_on="id", right_on="conceptId", how="left")
nodes = pd.merge(nodes, syn_grouped, left_on="id", right_on="conceptId", how="left")
nodes["term"] = nodes["term"].fillna("")
nodes["synonyms"] = nodes["synonyms"].fillna("")

# FSN 끝 괄호에서 19개 카테고리 추출 -> Neo4j 다중 라벨(Concept|Procedure 등) 부여
def extract_neo4j_labels(term):
    match = re.search(r"\(([^()]+)\)$", term.strip())
    if match:
        raw_tag = match.group(1).strip()
        clean_tag = re.sub(r"[^a-zA-Z0-9]+", "_", raw_tag).strip("_").capitalize()
        return f"Concept|{clean_tag}"
    return "Concept"

print("2/3. 유개념(Node Label) 분류 및 노드 TSV 생성 중...")
nodes["labels"] = nodes["term"].apply(extract_neo4j_labels)

nodes = nodes[["id", "term", "synonyms", "moduleId", "definitionStatusId", "labels"]]
nodes.columns = ["conceptId:ID", "term", "synonyms:string[]", "moduleId", "definitionStatusId", ":LABEL"]
nodes.to_csv(neo4j_concept, sep="\t", index=False)
print(f" -> 노드 생성 완료: {len(nodes):,}건 ({neo4j_concept})")

print("3/3. 종차(Edge Type) 분류 및 간선 TSV 생성 중...")
rels = pd.read_csv(rel_file, sep="\t", dtype=str)
active_rels = rels[rels["active"] == "1"][["sourceId", "destinationId", "typeId", "relationshipGroup"]].copy()

# SNOMED-CT 주요 핵심 종차(Attribute) 코드 매핑 (나머지는 HAS_ATTRIBUTE로 처리)
# REL_TYPE_MAP = {
#     # --- 기존 핵심 13개 ---
#     "116680003": "IS_A",                            # 유개념 계층
#     "363698007": "FINDING_SITE",                    # 병변 부위
#     "116676008": "ASSOCIATED_MORPHOLOGY",           # 병리학적 형태
#     "363704007": "PROCEDURE_SITE",                  # 시술 부위 (전체)
#     "405813007": "PROCEDURE_SITE_DIRECT",           # 직접 시술 부위
#     "405814001": "PROCEDURE_SITE_INDIRECT",         # 간접 시술 부위
#     "260686004": "METHOD",                          # 시술 방법 (절제, 주입 등)
#     "425391005": "USING_ACCESS_DEVICE",             # 접근 기구 (복강경 등)
#     "424226004": "USING_DEVICE",                    # 사용 기구
#     "127489000": "HAS_ACTIVE_INGREDIENT",           # 약제 주성분
#     "411116001": "HAS_MANUFACTURED_DOSE_FORM",      # 약제 제형
#     "762949000": "HAS_PRECISE_ACTIVE_INGREDIENT",   # 정밀 주성분
#     "246075003": "CAUSATIVE_AGENT",                 # 원인 물질/병원체

#     # --- 신규 추가 10개 (상위 핵심 속성) ---
#     "363714003": "INTERPRETS",                      # 검사/관찰 대상 항목
#     "363713009": "HAS_INTERPRETATION",              # 검사/관찰 해석 결과
#     "370135005": "PATHOLOGICAL_PROCESS",            # 병리적 과정 (감염, 자가면역 등)
#     "272741003": "LATERALITY",                      # 좌/우/양측 구분
#     "246454002": "OCCURRENCE",                      # 발생 시기 (선천성 등)
#     "42752001":  "DUE_TO",                          # 원인 (~로 인한)
#     "732943007": "HAS_BASIS_OF_STRENGTH_SUBSTANCE", # 약제 함량 기준 성분
#     "246093002": "COMPONENT",                       # 구성 성분
#     "363699004": "DIRECT_DEVICE",                   # 시술에 직접 쓰이는 기구
#     "424361007": "USING_SUBSTANCE",                 # 시술에 사용되는 물질
# }

REL_TYPE_MAP = {
    # --- 기존 핵심 13개 ---
    "116680003": "IS_A",                            # 유개념 계층
    "363698007": "FINDING_SITE",                    # 병변 부위
    "116676008": "ASSOCIATED_MORPHOLOGY",           # 병리학적 형태
    "363704007": "PROCEDURE_SITE",                  # 시술 부위 (전체)
    "405813007": "PROCEDURE_SITE_DIRECT",           # 직접 시술 부위
    "405814001": "PROCEDURE_SITE_INDIRECT",         # 간접 시술 부위
    "260686004": "METHOD",                          # 시술 방법 (절제, 주입 등)
    "425391005": "USING_ACCESS_DEVICE",             # 접근 기구 (복강경 등)
    "424226004": "USING_DEVICE",                    # 사용 기구
    "127489000": "HAS_ACTIVE_INGREDIENT",           # 약제 주성분
    "411116001": "HAS_MANUFACTURED_DOSE_FORM",      # 약제 제형
    "762949000": "HAS_PRECISE_ACTIVE_INGREDIENT",   # 정밀 주성분
    "246075003": "CAUSATIVE_AGENT",                 # 원인 물질/병원체

    # --- 신규 추가 10개 (상위 핵심 속성) ---
    "363714003": "INTERPRETS",                      # 검사/관찰 대상 항목
    "363713009": "HAS_INTERPRETATION",              # 검사/관찰 해석 결과
    "370135005": "PATHOLOGICAL_PROCESS",            # 병리적 과정 (감염, 자가면역 등)
    "272741003": "LATERALITY",                      # 좌/우/양측 구분
    "246454002": "OCCURRENCE",                      # 발생 시기 (선천성 등)
    "42752001":  "DUE_TO",                          # 원인 (~로 인한)
    "732943007": "HAS_BASIS_OF_STRENGTH_SUBSTANCE", # 약제 함량 기준 성분
    "246093002": "COMPONENT",                       # 구성 성분
    "363699004": "DIRECT_DEVICE",                   # 시술에 직접 쓰이는 기구
    "424361007": "USING_SUBSTANCE",                 # 시술에 사용되는 물질

    # --- 추가 승격 대상 (성격 및 대칭성 기반 추천) ---
    "363701004": "DIRECT_SUBSTANCE",                # 시술의 직접 대상 물질 (USING_SUBSTANCE와 대칭, 4,511건)
    "263502005": "CLINICAL_COURSE",                 # 임상 경과 (급성/만성 구분, 6,391건)
    "116686009": "HAS_SPECIMEN",                    # 검사 대상 검체 (검사-검체 교차 연결, 3,089건)
    "363702006": "HAS_FOCUS",                       # 행위의 대상 질환/소견 (진단/선별검사 등, 5,354건)
    "363703001": "HAS_INTENT",                      # 시술 목적/의도 (치료/진단/완화 등, 3,899건)
    "408729009": "FINDING_CONTEXT",                 # 소견 맥락 (의심/배제/확정 등, 2,607건)
    "246090004": "ASSOCIATED_FINDING",              # 연관 임상 소견 (2,590건)
    "363589002": "ASSOCIATED_PROCEDURE",            # 연관 시술 (2,550건)
}

active_rels["type"] = active_rels["typeId"].map(REL_TYPE_MAP).fillna("HAS_ATTRIBUTE")

edges = active_rels[["sourceId", "destinationId", "type", "typeId", "relationshipGroup"]]
edges.columns = [":START_ID", ":END_ID", ":TYPE", "typeId", "relationshipGroup:int"]
edges.to_csv(neo4j_relationships, sep="\t", index=False)
print(f" -> 간선 생성 완료: {len(edges):,}건 ({neo4j_relationships})")
print("완료! 이제 Neo4j import 폴더로 두 파일을 옮겨 적재하세요.")