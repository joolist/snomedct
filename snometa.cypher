bin\neo4j-admin.bat database import full neo4j ^
--delimiter="\t" ^
--array-delimiter="|" ^
--nodes=import\neo4j_concepts.tsv ^
--relationships=import\neo4j_relationships.tsv ^
--skip-bad-relationships=true ^
--overwrite-destination=true


// 1. Clinical finding (임상 소견 - 질병 및 증상)
MATCH (root {conceptId: '404684003'})<-[:IS_A*0..]-(n) SET n:Clinical_finding;

// 2. Procedure (시술 및 처치)
MATCH (root {conceptId: '71388002'})<-[:IS_A*0..]-(n) SET n:Procedure;

// 3. Body structure (신체 구조)
MATCH (root {conceptId: '123037004'})<-[:IS_A*0..]-(n) SET n:Body_structure;

// 4. Pharmaceutical / biologic product (의약품 및 생물학적 제제)
MATCH (root {conceptId: '373873005'})<-[:IS_A*0..]-(n) SET n:Pharmaceutical_product;

// 5. Substance (화학 물질 및 성분)
MATCH (root {conceptId: '105590001'})<-[:IS_A*0..]-(n) SET n:Substance;

// 6. Organism (병원체 및 생물체)
MATCH (root {conceptId: '410607006'})<-[:IS_A*0..]-(n) SET n:Organism;

// 7. Specimen (검체)
MATCH (root {conceptId: '123038009'})<-[:IS_A*0..]-(n) SET n:Specimen;

// 8. Physical object (의료기기 및 물리적 객체)
MATCH (root {conceptId: '260787004'})<-[:IS_A*0..]-(n) SET n:Physical_object;

// 9. Physical force (물리적 힘 - 방사선, 열 등)
MATCH (root {conceptId: '78621006'})<-[:IS_A*0..]-(n) SET n:Physical_force;

// 10. Event (사고 및 사건)
MATCH (root {conceptId: '272379006'})<-[:IS_A*0..]-(n) SET n:Event;

// 11. Environment or geographical location (환경 및 지리적 위치)
MATCH (root {conceptId: '308916002'})<-[:IS_A*0..]-(n) SET n:Environment_location;

// 12. Social context (사회적 맥락 - 직업, 가족 등)
MATCH (root {conceptId: '48176007'})<-[:IS_A*0..]-(n) SET n:Social_context;

// 13. Situation with explicit context (명시적 맥락 상황 - 과거력, 가족력 등)
MATCH (root {conceptId: '243796009'})<-[:IS_A*0..]-(n) SET n:Situation_explicit_context;

// 14. Staging and scales (병기 및 평가 척도)
MATCH (root {conceptId: '254291000'})<-[:IS_A*0..]-(n) SET n:Staging_and_scales;

// 15. Qualifier value (수식어 값 - 중증도, 좌/우 등)
MATCH (root {conceptId: '362981000'})<-[:IS_A*0..]-(n) SET n:Qualifier_value;

// 16. Observable entity (관찰 가능 항목 - 혈압, 체온 등)
MATCH (root {conceptId: '363787002'})<-[:IS_A*0..]-(n) SET n:Observable_entity;

// 17. Record artifact (의무기록 문서 및 서식)
MATCH (root {conceptId: '419891008'})<-[:IS_A*0..]-(n) SET n:Record_artifact;

// 18. SNOMED CT Model Component (메타데이터 및 모델 구성요소)
MATCH (root {conceptId: '900000000000441003'})<-[:IS_A*0..]-(n) SET n:Model_component;

// 19. Special concept (특수 개념 - 비활성/네임스페이스 등)
MATCH (root {conceptId: '370115009'})<-[:IS_A*0..]-(n) SET n:Special_concept;


/*******************************************************************************************/
// TBox 만들기
/*******************************************************************************************/
MATCH (a)-[r]->(b)
WHERE NOT a:snometa AND NOT b:snometa
WITH [l IN labels(a) WHERE l <> 'Concept'][0] AS source,
       type(r) AS rel,
       [l IN labels(b) WHERE l <> 'Concept'][0] AS target,
       count(*) AS cnt
WHERE source IS NOT NULL AND target IS NOT NULL

// 1. 출발 메타 노드: [:snometa :snometa_{source}]
CALL apoc.merge.node(
  ['snometa', 'snometa_' + source],
  {snometa_name: source}
) YIELD node AS m_src

// 2. 도착 메타 노드: [:snometa :snometa_{target}]
CALL apoc.merge.node(
  ['snometa', 'snometa_' + target],
  {snometa_name: target}
) YIELD node AS m_tgt

// 3. 메타 관계: [:snometa_{rel}] 및 건수(cnt) 기록
CALL apoc.merge.relationship(
  m_src,
  'snometa_' + rel,
  {snometa_rel: rel},
  {cnt: cnt},
  m_tgt,
  {cnt: cnt}
) YIELD rel AS m_rel

RETURN count(m_rel) AS created_meta_edges;



/*******************************************************************************************/
// HAS_ATTRIBUTE 관계를 가진 edge에 대해서 별도 edge로 승격
/*******************************************************************************************/
:auto MATCH ()-[r:HAS_ATTRIBUTE]->()
WHERE r.rel_name IN [
  "DIRECT_SUBSTANCE",    
  "CLINICAL_COURSE",     
  "HAS_SPECIMEN",        
  "HAS_FOCUS",           
  "HAS_INTENT",          
  "FINDING_CONTEXT",     
  "ASSOCIATED_FINDING",  
  "ASSOCIATED_PROCEDURE"
]
CALL (r) {
  CALL apoc.refactor.setType(r, r.rel_name) YIELD output
  RETURN output
} IN TRANSACTIONS OF 10000 ROWS
RETURN count(output) AS updated_cnt;




 MATCH  (n)
 WHERE  NOT n:snometa
  WITH  labels(n)[0] AS lbl, count(*) AS cnt
 WHERE  lbl IS NOT NULL
 MATCH  (m:snometa {snometa_name: lbl})
   SET  m.snometa_node_cnt = cnt
RETURN  m.snometa_name AS category, m.snometa_node_cnt AS node_count
 ORDER  BY node_count DESC;

 Match  (n)-[rel:IS_A]->(top:Substance {conceptId: '105590001'})
 WHERE  NOT n:snometa
Return  n,rel, top;

 Match  (top:Substance {conceptId: '105590001'})<-[rel:IS_A*1..4]-(n)
 WHERE  NOT n:snometa
Return  n,rel, top;

 Match  (n)-[rel:IS_A]->(parent)
 WHERE  NOT n:snometa
Return  labels(n)[0] as category, n.conceptId as conceptId, count(parent) as parent_cnt
 order  by parent_cnt desc
;

 Match  (n:snometa)-[rel]->(n2:snometa)
return  n, rel, n2
;

/*
  top_hierarchy별 semantic_tag별 개수 집계
*/
MATCH (c:Concept)
WHERE c.top_hierarchy IS NOT NULL
// 1단계: (top_hierarchy, semantic_tag) 쌍별 개수 집계
WITH c.top_hierarchy AS top_hierarchy,
     c.semantic_tag AS semantic_tag,
     count(c) AS semantic_tag_cnt

// 2단계: top_hierarchy별 전체 노드 수 합산
WITH top_hierarchy,
     sum(semantic_tag_cnt) AS top_hierarchy_cnt,
     collect({tag: semantic_tag, cnt: semantic_tag_cnt}) AS tags

// 3단계: 다시 행으로 펼쳐서 출력
UNWIND tags AS t
RETURN top_hierarchy,
       top_hierarchy_cnt AS total_top_nodes,
       t.tag AS semantic_tag,
       t.cnt AS semantic_tag_nodes
ORDER BY total_top_nodes DESC, top_hierarchy ASC, semantic_tag_nodes DESC
;


// 1. PROCEDURE_SITE 계열로 연결된 노드 집합(target_nodes) 확정
MATCH (n1:snometa)-[:snometa_PROCEDURE_SITE|snometa_PROCEDURE_SITE_DIRECT|snometa_PROCEDURE_SITE_INDIRECT]->(n2:snometa)
WITH collect(DISTINCT n1) + collect(DISTINCT n2) AS raw_nodes
WITH [n IN raw_nodes WHERE n IS NOT NULL] AS target_nodes

// 2. 그 노드들 사이의 PROCEDURE_SITE 관계 + IS_A 관계를 개별 간선(r)으로 펼쳐서 반환
MATCH (a:snometa)-[r:snometa_PROCEDURE_SITE|snometa_PROCEDURE_SITE_DIRECT|snometa_PROCEDURE_SITE_INDIRECT|snometa_IS_A]->(b:snometa)
WHERE a IN target_nodes
  AND b IN target_nodes
  //AND a <> b   // 자기 참조 루프(빨간 빙글빙글 화살표)도 보려면 이 줄만 지우세요
RETURN a, r, b
;

// top level hierarchy 별 IS_A 관계만 추출
Match (a:snometa {toplevel_hierarchy: "Body structure"})
with collect(a) as nodes
Match (a)-[r:snometa_IS_A]->(b)
where a in nodes
  and b in nodes
return a, r, b
;


// 루트(138875005)에서 IS_A 역방향으로 BFS 탐색 → min_hop 일괄 저장
MATCH (root:Concept {conceptId: '138875005'})
CALL apoc.path.spanningTree(root, {
    relationshipFilter: '<IS_A',
    bfs: true
}) YIELD path
WITH last(nodes(path)) AS child, length(path) AS min_h
SET child.min_hop = min_h;



/*************************************************************/
// 수작업으로 Sample 만들기
MATCH (p:Concept {term: "Monitored anesthesia care sedation (procedure)"})
MATCH (q:Concept {term: "Intravenous route (qualifier value)"})

MERGE (o:OrderItem {
  Item_id : '100010',
  Item_name: "Maintenance of Anesthesia-Intravenous Monitored Anesthesia Care (30분초과 15분당)"
})
SET o.phase = "maintenance",
    o.additional_information = "30분초과 15분당"

// 3. OrderItem(o)을 중심축으로 각각의 SNOMED-CT 노드에 개별 연결
MERGE (o)-[r1:MAP_FOCUS]->(p)
MERGE (o)-[r2:MAP_ROUTE]->(q)

return o, r1, r2, p, q
;
/*************************************************************/


// 1. 기존 SNOMED-CT 원본 노드 3개 조회 (conceptId 기준)
MATCH (p:Concept   {conceptId: "274507007"}) // Operative general anesthesia (procedure)
MATCH (sub:Concept {conceptId: "266802007"}) // Endotracheal anesthesia (procedure)
MATCH (d:Concept   {conceptId: "470520001"}) // Anesthesia workstation, closed-circuit (physical object)

// 2. 병원 처방(OrderItem) 노드 생성/갱신
MERGE (o:OrderItem {
  Item_id: "100011"
})
SET o.Item_name = "Basic Anesthetic Management-Endotracheal Closed Circuit General Anesthesia (1시간기준)",
    o.phase = "basic",
    o.additional_information = "1시간기준"

// 3. OrderItem(o)을 중심축으로 각 SNOMED-CT 노드에 개별 연결
MERGE (o)-[r1:MAP_FOCUS]->(p)
MERGE (o)-[r2:MAP_SUB_PROCEDURE]->(sub)
MERGE (o)-[r3:MAP_USING_DEVICE]->(d)

RETURN o, r1, r2, r3, p, sub, d;


// 1. 기존 SNOMED-CT 원본 노드 3개 조회 (conceptId 기준)
MATCH (p:Concept   {conceptId: "274507007"}) // Operative general anesthesia (procedure)
MATCH (ctx:Concept {conceptId: "64915003"}) // Endotracheal anesthesia (procedure)
MATCH (ctx_site:Concept   {conceptId: "80891009"}) // Anesthesia workstation, closed-circuit (physical object)

// 2. 병원 처방(OrderItem) 노드 생성/갱신
MERGE (o:OrderItem {
  Item_id: "100014"
})
SET o.Item_name = "Basic Anesthetic Management-Heart Surgery General Anesthesia (1시간기준)",
    o.phase = "basic",
    o.additional_information = "1시간기준"

// 3. OrderItem(o)을 중심축으로 각 SNOMED-CT 노드에 개별 연결
MERGE (o)-[r1:MAP_FOCUS]->(p)
MERGE (o)-[r2:MAP_CONTEXT_PROCEDURE]->(ctx)
MERGE (o)-[r3:MAP_CONTEXT_SITE]->(ctx_site)

RETURN o, r1, r2, r3, p, ctx, ctx_site;


Cypher
// 1. (미생성 시) 인덱스 확인/생성
CREATE CONSTRAINT concept_id_unique IF NOT EXISTS
FOR (c:Concept) REQUIRE c.conceptId IS UNIQUE;

// 2. 한글 대표용어 & 동의어 일괄 병합 적재
:auto LOAD CSV WITH HEADERS FROM 'file:///neo4j_ko_terms.tsv' AS row
FIELDTERMINATOR '\t'
CALL (row) {
  MATCH (c:Concept {conceptId: row.conceptId})
  SET c.term_ko = CASE WHEN row.term_ko <> '' THEN row.term_ko ELSE c.term_ko END,
      c.synonyms_ko = CASE WHEN row.synonyms_ko <> '' THEN split(row.synonyms_ko, '|') ELSE c.synonyms_ko END
} IN TRANSACTIONS OF 10000 ROWS
;


/**************************************************************/
/**************************************************************/
/**************************************************************/

// "개흉적 심장수술마취관리기본 (1시간 기준)" 
Match (o:OrderItem)-[r]->(c:Concept)-[r2*1..2]->(c2:Concept)
where o.Item_id in ['100011', '100015']
