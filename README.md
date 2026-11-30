# Reclamações do consumidor (consumidor.gov.br)

![Capa do projeto Reclamações do consumidor com prévia do painel e as tecnologias usadas](reports/prints/social-preview.png)

[Abrir o painel para celular, com análise e previsão](https://mbenchimol28.github.io/reclamacoes-consumidor-gov/)

Este projeto analisa 4 milhões de reclamações reais para responder: quais setores e empresas resolvem melhor, e o que separa uma reclamação resolvida de uma não resolvida?

O repositório tem um ETL em Python, um banco DuckDB, consultas SQL, um painel em Streamlit e um modelo de regressão logística.

![Painel](reports/prints/painel.png)

## Contexto

Trabalhei anos no atendimento ao cliente, acompanhando CSAT e tempo de resposta. Aqui olho para o mercado inteiro, com os dados públicos da plataforma do governo.

## Dados

- **Fonte:** [consumidor.gov.br, aba Dados Abertos](https://www.consumidor.gov.br/pages/dadosabertos/externo/), da Secretaria Nacional do Consumidor. Os dados são públicos e anonimizados.
- **Período:** reclamações finalizadas de novembro de 2025 a outubro de 2026, em 12 arquivos mensais.
- **Tamanho:** 4.087.688 reclamações de 1.874 empresas. São 1,5 GB de CSV, que viram cerca de 86 MB no DuckDB.

## ETL e problemas da fonte

O `src/etl.py` lista as publicações do site, baixa os 12 meses mais recentes e carrega tudo numa tabela DuckDB. Os arquivos não seguem um padrão único, então o script trata cada caso:

| Problema encontrado | Como tratei |
|---|---|
| Nomes de coluna mudaram em out/2026 (`Data Finalização` virou `data_finalizacao`) | Padronizo cada nome (sem acento, minúsculo, com `_`) e junto os meses pelo nome das colunas (`UNION ALL BY NAME`) |
| Datas em dois formatos (`05/11/2025` e `2025-11-05`) | `coalesce` de dois `try_strptime` |
| Um mês compactado em Deflate64, que o `zipfile` do Python não abre | Leio os bytes comprimidos do zip e descompacto com `inflate64` |
| Um mês com um `.7z` dentro do `.zip` | Extraio o `.7z` em memória com `py7zr` |
| `S`/`Sim` e `N`/`Não` misturados | Convertidos para booleano |
| Tempo de resposta negativo em alguns registros | Convertido para nulo |
| Site respondendo com erro 504 | Novas tentativas com espera; se continuar fora do ar, usa os arquivos já baixados |

Ao final, o ETL confere que nenhuma data se perdeu e que toda nota está entre 1 e 5.

## Principais achados

1. Só 37,8% das reclamações avaliadas são resolvidas, e apenas 30% dos consumidores chegam a avaliar. A nota média é 2,4 de 5.
2. Bancos, financeiras e administradoras de cartão concentram 42,2% das reclamações e resolvem 26,3% delas. Telecom, setor com má fama, resolve 68,8%, a melhor taxa entre os setores com 10 mil ou mais reclamações. Fabricantes de eletroeletrônicos resolvem 17,8% das avaliadas, e provedores de conteúdo na internet, 10,2%. Estão no fim da lista.
3. Responder rápido não basta para resolver. Respostas em até 1 dia resolvem 31,1% dos casos, contra 41,4% das respostas que levam de 4 a 10 dias. O modelo indica que isso depende de quais empresas respondem rápido. Descontando empresa e setor, responder em 1 dia é neutro; o que derruba a resolução é passar de 10 dias.
4. O tipo de problema pesa. Problemas de entrega são resolvidos em 53% dos casos, e vício de qualidade, em 29,5%. Cobrança e contestação somam mais da metade do total (54,4%).
5. O volume mais que dobrou em 8 meses, de 192 mil reclamações em nov/2025 para 432 mil em jul/2026.

Entre as 100 empresas com 2 mil ou mais reclamações avaliadas, a taxa de resolução vai de 75,6% (Azul) a 4,8% (Facebook/Instagram). O ranking completo está em `sql/03_ranking_empresas.sql` e no painel.

## Modelo

Uma regressão logística prevê se uma reclamação avaliada será resolvida. O treino usa uma amostra de 400 mil reclamações e as variáveis são: setor, empresa (as 100 maiores), grupo do problema, como a compra foi feita, se o consumidor procurou a empresa antes, faixa de tempo de resposta, região e faixa etária.

A AUC no teste é de 0,74. Para este projeto, os coeficientes importam mais do que a previsão, porque mostram o efeito de cada variável já descontando empresa e setor:

![Efeitos do modelo](reports/figuras/5-modelo-efeitos.png)

- Passar de 10 dias para responder é o fator negativo mais forte entre as faixas de tempo.
- Quem já tinha procurado a empresa antes tem menos chance de resolver. São os casos que já falharam no SAC.
- Problemas de saúde e segurança e de vício de qualidade são os mais difíceis de resolver.

## Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| `src/etl.py` | Baixa, extrai, limpa e carrega os dados no DuckDB |
| `sql/` | 7 consultas: visão geral, setores, ranking de empresas, tempo × resolução, problemas, contato prévio e evolução mensal |
| `notebooks/analise.ipynb` | Roda as consultas, gera os gráficos e treina o modelo |
| `app/painel.py` | Painel em Streamlit com filtro por setor e UF, e ranking com volume mínimo ajustável |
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

python src/etl.py                   # 12 meses (cerca de 130 MB de download, 1,5 GB descompactados)
streamlit run app/painel.py         # abre o painel em http://localhost:8501
jupyter notebook notebooks/analise.ipynb
```

Para baixar 24 meses, use `python src/etl.py 24`.

## Próximos passos

- Publicar o painel no Streamlit Community Cloud, com uma amostra do banco.
- Calcular a taxa de reclamações por cliente de cada empresa. Hoje o volume favorece quem tem mais clientes.
- Agendar o ETL para rodar todo mês com GitHub Actions.

## Ferramentas

Python (pandas, DuckDB, scikit-learn, matplotlib, Streamlit), SQL e Jupyter.

## Licença

O código está sob a [licença MIT](LICENSE). Os dados são publicados pela Secretaria Nacional do Consumidor, na aba Dados Abertos do consumidor.gov.br.
