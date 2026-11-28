-- Ranking de empresas com volume mínimo (2 mil reclamações avaliadas),
-- para não premiar quem tem poucas reclamações e 100% de resolução por acaso.
WITH por_empresa AS (
    SELECT empresa,
           any_value(segmento)                       AS segmento,
           count(*)                                  AS reclamacoes,
           count(*) FILTER (WHERE avaliada)          AS avaliadas,
           round(100 * avg(resolvida::int), 1)       AS pct_resolvidas,
           round(avg(nota), 2)                       AS nota_media,
           round(avg(tempo_resposta), 1)             AS dias_resposta
    FROM reclamacoes
    GROUP BY empresa
    HAVING count(*) FILTER (WHERE avaliada) >= 2000
)
SELECT *,
       rank() OVER (ORDER BY pct_resolvidas DESC) AS posicao,
       count(*) OVER ()                           AS empresas_no_ranking
FROM por_empresa
ORDER BY pct_resolvidas DESC;
