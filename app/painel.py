"""Painel das reclamações do consumidor.gov.br.  Rodar: streamlit run app/painel.py"""
from pathlib import Path

import altair as alt
import duckdb
import streamlit as st

BANCO = Path(__file__).resolve().parents[1] / "data" / "reclamacoes.duckdb"
st.set_page_config(page_title="Reclamações do consumidor", layout="wide")


@st.cache_resource
def conexao():
    return duckdb.connect(str(BANCO), read_only=True)


@st.cache_data
def consulta(sql, params=()):
    return conexao().execute(sql, list(params)).df()


st.title("Reclamações do consumidor.gov.br")
periodo = consulta("SELECT min(mes) de, max(mes) ate FROM reclamacoes").iloc[0]
st.caption(f"Reclamações finalizadas de {periodo.de:%m/%Y} a {periodo.ate:%m/%Y} · dados abertos da Senacon")

# Filtros: setor e UF. "Todos" vira NULL, e o SQL ignora o filtro.
c1, c2 = st.columns([3, 1])
setores = ["Todos"] + consulta("SELECT DISTINCT segmento FROM reclamacoes WHERE segmento IS NOT NULL ORDER BY 1").segmento.tolist()
ufs = ["Todas"] + consulta("SELECT DISTINCT uf FROM reclamacoes WHERE uf IS NOT NULL ORDER BY 1").uf.tolist()
setor = c1.selectbox("Setor", setores)
uf = c2.selectbox("UF", ufs)
filtro = "(? IS NULL OR segmento = ?) AND (? IS NULL OR uf = ?)"
p = (None if setor == "Todos" else setor,) * 2 + (None if uf == "Todas" else uf,) * 2

kpi = consulta(f"""
    SELECT count(*) n, avg(resolvida::int) res, avg(nota) nota, avg(tempo_resposta) dias, avg(avaliada::int) aval
    FROM reclamacoes WHERE {filtro}""", p).iloc[0]
k = st.columns(4)
k[0].metric("Reclamações", f"{kpi.n:,.0f}".replace(",", "."))
k[1].metric("Resolvidas (das avaliadas)", f"{kpi.res:.1%}".replace(".", ","))
k[2].metric("Nota média (1 a 5)", f"{kpi.nota:.2f}".replace(".", ","))
k[3].metric("Dias para responder", f"{kpi.dias:.1f}".replace(".", ","))

e, d = st.columns(2)
with e:
    st.subheader("Volume e resolução por mês")
    mensal = consulta(f"""
        SELECT strftime(mes, '%Y-%m') AS mes, count(*) AS reclamacoes, round(100 * avg(resolvida::int), 1) AS pct_resolvidas
        FROM reclamacoes WHERE {filtro} GROUP BY 1 ORDER BY 1""", p).set_index("mes")
    st.bar_chart(mensal.reclamacoes, height=240)
    st.line_chart(mensal.pct_resolvidas, height=180)
with d:
    st.subheader("Tipos de problema")
    prob = consulta(f"""
        SELECT grupo_problema AS problema, count(*) AS reclamacoes,
               round(100 * avg(resolvida::int), 1) AS pct_resolvidas
        FROM reclamacoes WHERE {filtro} GROUP BY 1 ORDER BY 2 DESC LIMIT 8""", p)
    st.altair_chart(
        alt.Chart(prob).mark_bar().encode(x=alt.X("reclamacoes", title=None),
                                          y=alt.Y("problema", sort="-x", title=None)).properties(height=240),
        use_container_width=True)
    st.dataframe(prob, hide_index=True, use_container_width=True)

st.subheader("Empresas")
minimo = st.slider("Mínimo de reclamações avaliadas para entrar no ranking", 50, 5000, 500, step=50)
emp = consulta(f"""
    SELECT empresa, count(*) AS reclamacoes, count(*) FILTER (WHERE avaliada) AS avaliadas,
           round(100 * avg(resolvida::int), 1) AS pct_resolvidas, round(avg(nota), 2) AS nota_media,
           round(avg(tempo_resposta), 1) AS dias_resposta
    FROM reclamacoes WHERE {filtro}
    GROUP BY 1 HAVING count(*) FILTER (WHERE avaliada) >= ?
    ORDER BY pct_resolvidas DESC""", p + (minimo,))
st.dataframe(
    emp, hide_index=True, use_container_width=True, height=380,
    column_config={"pct_resolvidas": st.column_config.ProgressColumn("% resolvidas", min_value=0, max_value=100, format="%.1f%%")},
)
st.caption("A taxa de resolução considera só as reclamações que o consumidor avaliou (cerca de 30% do total).")
