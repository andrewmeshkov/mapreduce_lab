WITH jobs AS (
 SELECT id, skills
 FROM read_json('s3://hh-lake/raw/jobs.jsonl',format='newline_delimited',
    columns={id:'VARCHAR',title:'VARCHAR',skills:'VARCHAR[]'})
 WHERE regexp_matches(lower(title), '(^|[^\p{L}\p{N}_])java([^\p{L}\p{N}_]|$)')
), singles AS (
 SELECT DISTINCT id, lower(trim(skill)) AS a
 FROM jobs, unnest(skills) AS u(skill)
 WHERE trim(skill)<>''
), pairs AS (
 SELECT l.id,l.a,r.a AS b FROM singles l JOIN singles r ON l.id=r.id AND l.a<r.a
), stacks AS (
 SELECT [a] AS item FROM singles
 UNION ALL SELECT [a,b] FROM pairs
 UNION ALL SELECT [p.a,p.b,r.a] FROM pairs p JOIN singles r ON p.id=r.id AND p.b<r.a
)
SELECT item,count(*) AS freq FROM stacks GROUP BY item;

