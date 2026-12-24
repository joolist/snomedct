import csv
import pandas as pd

# 1. 한국판 RF2 파일 경로 (실제 다운로드 파일명에 맞게 수정)
ko_desc_file = r".\tsv\sct2_Description_Snapshot-ko_KR1000267_20260615.txt"
ko_lang_file = r".\tsv\der2_cRefset_LanguageSnapshot-ko_KR1000267_20260615.txt"
out_ko_tsv   = r".\tsv\neo4j_ko_terms.tsv"

# 2. 활성 한글 Description 로딩
descs = pd.read_csv(ko_desc_file, sep="\t", dtype=str, quoting=csv.QUOTE_NONE, keep_default_na=False)
active_ko = descs[(descs["active"] == "1") & (descs["languageCode"] == "ko")][["id", "conceptId", "typeId", "term"]].copy()

# 3. Language Refset 로딩 (PT / Acceptable 구분)
lang = pd.read_csv(ko_lang_file, sep="\t", dtype=str, quoting=csv.QUOTE_NONE, keep_default_na=False)
active_lang = lang[lang["active"] == "1"][["referencedComponentId", "acceptabilityId"]].copy()

merged = pd.merge(active_ko, active_lang, left_on="id", right_on="referencedComponentId", how="left")

# 4. 한글 대표용어(PT: 900000000000548007) 추출
pt_ko = (
    merged[merged["acceptabilityId"] == "900000000000548007"][["conceptId", "term"]]
    .drop_duplicates(subset=["conceptId"])
)
pt_ko.columns = ["conceptId", "term_ko"]

# 5. 한글 동의어(Synonym) 배열화 (파이프 '|' 구분)
syn_ko = merged[merged["typeId"] == "900000000000013009"][["conceptId", "term"]].drop_duplicates().copy()
syn_ko["term"] = syn_ko["term"].str.replace("|", "/", regex=False)
syn_grouped = syn_ko.groupby("conceptId")["term"].apply(lambda x: "|".join(x)).reset_index()
syn_grouped.columns = ["conceptId", "synonyms_ko"]

# 6. 병합 및 저장
ko_final = pd.merge(pt_ko, syn_grouped, on="conceptId", how="outer").fillna("")
ko_final.to_csv(out_ko_tsv, sep="\t", index=False)
print(f"한글 용어 TSV 생성 완료: {len(ko_final):,}건 -> {out_ko_tsv}")