-- Responder rápido ajuda a resolver? Resolução e nota por faixa de tempo de resposta.
SELECT CASE
           WHEN tempo_resposta <= 1  THEN '1. Até 1 dia'
           WHEN tempo_resposta <= 3  THEN '2. 2 a 3 dias'
           WHEN tempo_resposta <= 6  THEN '3. 4 a 6 dias'
           WHEN tempo_resposta <= 10 THEN '4. 7 a 10 dias'
           ELSE                           '5. Mais de 10 dias'
       END                                          AS faixa,
       count(*)                                     AS reclamacoes,
       round(100 * avg(resolvida::int), 1)          AS pct_resolvidas,
       round(avg(nota), 2)                          AS nota_media
FROM reclamacoes
WHERE tempo_resposta IS NOT NULL AND respondida
GROUP BY 1
ORDER BY 1;
