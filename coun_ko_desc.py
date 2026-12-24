import pandas as pd, csv

ko_desc_file = r".\tsv\sct2_Description_Snapshot-ko_KR1000267_20260615.txt"
descs = pd.read_csv(ko_desc_file, sep="\t", dtype=str, quoting=csv.QUOTE_NONE, keep_default_na=False)
active_ko = descs[(descs["active"] == "1") & (descs["languageCode"] == "ko")]

print("활성 한글 Description 전체 행 수:", len(active_ko))
print("중복 제거된 고유 conceptId 수:", active_ko["conceptId"].nunique())