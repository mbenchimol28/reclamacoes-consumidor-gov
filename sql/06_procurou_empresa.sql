-- Quem tentou resolver com a empresa antes de reclamar tem mais ou menos sucesso?
SELECT CASE WHEN procurou_empresa THEN 'Procurou a empresa antes' ELSE 'Não procurou' END AS grupo,
       count(*)                            AS reclamacoes,
       round(100 * avg(resolvida::int), 1) AS pct_resolvidas,
       round(avg(nota), 2)                 AS nota_media
FROM reclamacoes
GROUP BY 1
ORDER BY 1;
