-- Evolução mensal: volume, resolução e tempo de resposta.
SELECT mes,
       count(*)                            AS reclamacoes,
       round(100 * avg(resolvida::int), 1) AS pct_resolvidas,
       round(avg(nota), 2)                 AS nota_media,
       round(avg(tempo_resposta), 1)       AS dias_resposta
FROM reclamacoes
GROUP BY mes
ORDER BY mes;
