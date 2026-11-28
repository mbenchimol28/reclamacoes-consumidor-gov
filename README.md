# Reclamações do consumidor (consumidor.gov.br)

Quatro milhões de reclamações reais para responder: **quais setores e empresas resolvem melhor, e o que separa uma reclamação resolvida de uma não resolvida?**

ETL em Python, banco DuckDB, consultas SQL, um painel em Streamlit e um modelo de regressão logística.

![Painel](reports/prints/painel.png)

## Por que essa pergunta

Passei anos do outro lado dessa tela, no atendimento ao cliente, olhando CSAT e tempo de resposta. Aqui olho para o mercado inteiro com os dados públicos da plataforma do governo.

## Dados

- **Fonte:** [consumidor.gov.br, aba Dados Abertos](https://www.consumidor.gov.br/pages/dadosabertos/externo/) (Secretaria Nacional do Consumidor). Dados públicos e anonimizados.
- **Período:** reclamações finalizadas de novembro de 2025 a outubro de 2026 (12 arquivos mensais).
- **Tamanho:** 4.087.688 reclamações de 1.874 empresas. 1,5 GB de CSV, 83 MB no DuckDB.

## O ETL e as armadilhas da fonte

O `src/etl.py` lista as publicações do site, baixa os 12 meses mais recentes, extrai e carrega numa tabela DuckDB. Os arquivos não seguem um padrão, e o script trata cada caso:

| Problema encontrado | Como tratei |
|---|---|
| Nomes de coluna mudaram em out/2026 (`Data Finalização` → `data_finalizacao`) | Padronizo cada nome (sem acento, minúsculo, `_`) e uno os meses por nome (`UNION ALL BY NAME`) |
| Datas em dois formatos (`05/11/2025` e `2025-11-05`) | `coalesce` de dois `try_strptime` |
| Um mês compactado em Deflate64, que o `zipfile` do Python não abre | Leio os bytes comprimidos do zip e descompacto com `inflate64` |
| Um mês com um `.7z` dentro do `.zip` | Extraio o `.7z` em memória com `py7zr` |
| `S`/`Sim` e `N`/`Não` misturados | Viram booleano |
| Tempo de resposta negativo em alguns registros | Vira nulo |
| Site respondendo 504 | Novas tentativas com espera; se continuar fora, usa os arquivos já baixados |

No fim, o ETL confere que nenhuma data se perdeu e que toda nota está entre 1 e 5.

## Principais achados

1. **Só 37,8% das reclamações avaliadas são resolvidas**, e só 30% dos consumidores chegam a avaliar. A nota média é 2,4 de 5.
2. **Bancos e cartões são 42,8% de todas as reclamações e resolvem 26,3%.** Telecom, o setor com fama de vilão, resolve 68,8%: a melhor taxa entre os setores com 10 mil+ reclamações. Fabricantes de eletrônicos (17,8%) e provedores de conteúdo na internet (10,2%) estão no fim da lista.
3. **Responder rápido não é resolver.** Respostas em até 1 dia resolvem 31,1%, contra 41,4% das que levam de 4 a 10 dias. O modelo mostra que isso vem de *quais* empresas respondem rápido: descontando empresa e setor, responder em 1 dia é neutro, e o que derruba a resolução é passar de 10 dias.
4. **O tipo de problema pesa.** Problemas de entrega são resolvidos em 53% dos casos; vício de qualidade, em 29,5%. Cobrança/contestação é mais da metade de tudo (54,4%).
5. **O volume mais que dobrou em 8 meses:** de 192 mil reclamações em nov/2025 para 432 mil em jul/2026.

Entre as 100 empresas com 2 mil+ reclamações avaliadas, a taxa de resolução vai de 75,6% (Azul) a 4,8% (Facebook/Instagram). O ranking completo está em `sql/03_ranking_empresas.sql` e no painel.

## Modelo (bônus)

Regressão logística para prever se uma reclamação avaliada será resolvida, com 400 mil reclamações de amostra. Variáveis: setor, empresa (as 100 maiores), grupo de problema, como comprou, se procurou a empresa antes, faixa de tempo de resposta, região e faixa etária.

**AUC de 0,74 no teste.** O mais útil não é prever, e sim ler os coeficientes já descontando empresa e setor:

![Efeitos do modelo](reports/figuras/5-modelo-efeitos.png)

- Passar de 10 dias para responder é o maior fator negativo entre as faixas de tempo.
- Quem já tinha procurado a empresa antes tem *menos* chance de resolver: são os casos que já falharam no SAC.
- Saúde e segurança e vício de qualidade são os problemas mais difíceis de resolver.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| `src/etl.py` | Baixa, extrai, limpa e carrega no DuckDB |
| `sql/` | 7 consultas: visão geral, setores, ranking de empresas, tempo × resolução, problemas, contato prévio, mensal |
| `notebooks/analise.ipynb` | Roda as consultas, gera os gráficos e treina o modelo |
| `app/painel.py` | Painel Streamlit com filtro por setor e UF e ranking com volume mínimo ajustável |
| `reports/` | Gráficos e print do painel |

## Gráficos

| | |
|---|---|
| ![Setores](reports/figuras/2-resolucao-por-setor.png) | ![Empresas](reports/figuras/3-ranking-empresas.png) |
| ![Tempo](reports/figuras/4-tempo-vs-resolucao.png) | ![Volume](reports/figuras/1-volume-mensal.png) |

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate              # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

python src/etl.py                   # 12 meses (~130 MB de download, 1,5 GB descompactado)
streamlit run app/painel.py         # abre o painel em http://localhost:8501
jupyter notebook notebooks/analise.ipynb
```

`python src/etl.py 24` baixa 24 meses.

## Próximos passos

- Publicar o painel no Streamlit Community Cloud com uma amostra do banco.
- Taxa de reclamações por cliente de cada empresa (hoje o volume favorece quem tem mais clientes).
- Agendar o ETL para rodar todo mês com GitHub Actions.

## Ferramentas

Python (pandas, DuckDB, scikit-learn, matplotlib, Streamlit) · SQL · Jupyter
