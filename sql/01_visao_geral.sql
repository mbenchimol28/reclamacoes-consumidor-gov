-- Números gerais do período.
-- "Resolvida" só existe quando o consumidor avaliou; por isso a taxa de resolução é sobre as avaliadas.
SELECT count(*)                                              AS reclamacoes,
       count(DISTINCT empresa)                               AS empresas,
       min(mes)                                              AS de,
       max(mes)                                              AS ate,
       round(100 * avg(respondida::int), 1)                  AS pct_respondidas,
       round(100 * avg(avaliada::int), 1)                    AS pct_avaliadas,
       round(100 * avg(resolvida::int), 1)                   AS pct_resolvidas_das_avaliadas,
       round(avg(nota), 2)                                   AS nota_media,
       round(avg(tempo_resposta), 1)                         AS dias_resposta_medio
FROM reclamacoes;
