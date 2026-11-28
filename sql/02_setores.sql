-- Resolução, nota e tempo de resposta por setor (segmento de mercado), com pelo menos 10 mil reclamações.
SELECT segmento,
       count(*)                                    AS reclamacoes,
       round(100 * count(*) / sum(count(*)) OVER (), 1) AS pct_do_total,
       count(*) FILTER (WHERE avaliada)            AS avaliadas,
       round(100 * avg(resolvida::int), 1)         AS pct_resolvidas,
       round(avg(nota), 2)                         AS nota_media,
       round(avg(tempo_resposta), 1)               AS dias_resposta
FROM reclamacoes
GROUP BY segmento
HAVING count(*) >= 10000
ORDER BY pct_resolvidas DESC;
