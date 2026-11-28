-- Tipos de problema: volume e taxa de resolução (grupos com pelo menos 20 mil reclamações).
SELECT grupo_problema,
       count(*)                                         AS reclamacoes,
       round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct_do_total,
       round(100 * avg(resolvida::int), 1)              AS pct_resolvidas,
       round(avg(nota), 2)                              AS nota_media
FROM reclamacoes
GROUP BY 1
HAVING count(*) >= 20000
ORDER BY reclamacoes DESC;
