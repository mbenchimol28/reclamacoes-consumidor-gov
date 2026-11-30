"""ETL das reclamações finalizadas do consumidor.gov.br.

1. Lista as publicações de dados abertos do site e baixa os N meses mais recentes (zip mensal).
2. Extrai os CSVs.
3. Carrega tudo numa tabela DuckDB (data/reclamacoes.duckdb), com nomes de coluna padronizados,
   datas convertidas e colunas derivadas (mes, resolvida, avaliada).

Uso: python src/etl.py [meses]   (padrão: 12)
"""
import io
import json
import re
import sys
import time
import unicodedata
import zipfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import duckdb
import inflate64
import py7zr

DEFLATE64 = 9


def ler_membro(zf, nome):
    """Lê um arquivo de dentro do zip. O zipfile do Python não abre Deflate64, então
    nesse caso lê os bytes comprimidos direto do disco e descompacta com o inflate64."""
    info = zf.getinfo(nome)
    if info.compress_type != DEFLATE64:
        return zf.read(nome)
    zf.fp.seek(info.header_offset)
    cabecalho = zf.fp.read(30)
    tam_nome = int.from_bytes(cabecalho[26:28], "little")
    tam_extra = int.from_bytes(cabecalho[28:30], "little")
    zf.fp.seek(info.header_offset + 30 + tam_nome + tam_extra)
    dados = inflate64.Inflater().inflate(zf.fp.read(info.compress_size))
    assert len(dados) == info.file_size, f"{nome}: tamanho descompactado não confere"
    return dados

SITE = "https://www.consumidor.gov.br"
RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
CSV = RAW / "csv"
BANCO = RAIZ / "data" / "reclamacoes.duckdb"
NOME_PACOTE = re.compile(r"finalizadas_[^/\\:\x00]+\.zip")


def get(url, tentativas=4):
    # o site às vezes responde 504; tenta de novo com espera crescente
    for i in range(tentativas):
        try:
            return urlopen(Request(url, headers={"User-Agent": "portfolio-etl"}), timeout=120)
        except (HTTPError, URLError) as erro:
            if i == tentativas - 1:
                raise
            print(f"  {erro}, tentando de novo...")
            time.sleep(10 * (i + 1))


def baixar(meses):
    try:
        resposta = get(f"{SITE}/pages/publicacao/externo/publicacoes.json?indicadorTipoPublicacao=2").read()
    except (HTTPError, URLError):
        locais = sorted(RAW.glob("finalizadas_*.zip"))[-meses:]
        if not locais:
            raise
        print(f"site fora do ar; usando os {len(locais)} arquivos já baixados")
        return locais
    lista = json.loads(resposta.decode("latin-1"))  # o site responde em ISO-8859-1
    mensais = sorted((p for p in lista if NOME_PACOTE.fullmatch(p["nomeArquivo"])),
                     key=lambda p: p["nomeArquivo"], reverse=True)[:meses]
    RAW.mkdir(parents=True, exist_ok=True)
    for p in mensais:
        destino = RAW / p["nomeArquivo"]
        if not destino.exists():
            print("baixando", destino.name)
            destino.write_bytes(get(f"{SITE}/pages/publicacao/externo/{p['codigo']}/download").read())
    return sorted(RAW / p["nomeArquivo"] for p in mensais)


def extrair(zips):
    # Os arquivos não seguem um padrão: a maioria é zip comum, alguns usam Deflate64
    # (ver ler_membro) e um traz um .7z dentro do .zip.
    CSV.mkdir(parents=True, exist_ok=True)
    for z in zips:
        destino = CSV / (z.stem + ".csv")
        if destino.exists():
            continue
        with zipfile.ZipFile(z) as zf:
            for nome in zf.namelist():
                if Path(nome).name == destino.name:
                    destino.write_bytes(ler_membro(zf, nome))
                elif nome.endswith(".7z"):
                    with py7zr.SevenZipFile(io.BytesIO(ler_membro(zf, nome))) as sz:
                        sz.extract(CSV, targets=[destino.name])
        assert (CSV / (z.stem + ".csv")).exists(), f"{z.name} não gerou {z.stem}.csv"


def padronizar(nome):
    """'Data Finalização' e 'data_finalizacao' viram a mesma coisa: data_finalizacao."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return "_".join(sem_acento.lower().replace("/", " ").split())


def ler_csv(con, caminho):
    dados = con.read_csv(str(caminho), delimiter=";", header=True, all_varchar=True)
    return dados.select(*(duckdb.ColumnExpression(nome).alias(padronizar(nome)) for nome in dados.columns))


def carregar():
    con = duckdb.connect(str(BANCO))
    # Os nomes das colunas mudam entre publicações (com acento e espaço até set/2026, snake_case
    # depois). Cada arquivo é lido com os nomes padronizados e os meses são unidos pelo nome.
    partes = []
    for arq in sorted(CSV.glob("finalizadas_*.csv")):
        view = f"mes_{len(partes)}"
        con.register(view, ler_csv(con, arq))
        partes.append(f"SELECT * FROM {view}")
    con.execute("CREATE OR REPLACE TEMP VIEW bruto AS " + " UNION ALL BY NAME ".join(partes))
    con.execute("""
        CREATE OR REPLACE TABLE reclamacoes AS
        WITH limpo AS (
            SELECT *,
                   -- a data vem como 05/11/2025 até set/2026 e como 2025-11-05 depois
                   coalesce(try_strptime(data_finalizacao, '%d/%m/%Y'),
                            try_strptime(data_finalizacao, '%Y-%m-%d'))::date AS data_fin
            FROM bruto
        )
        SELECT
            regiao, uf, cidade,
            nullif(upper(sexo), 'NULL')                                  AS sexo,
            faixa_etaria,
            data_fin                                                     AS data_finalizacao,
            date_trunc('month', data_fin)::date                          AS mes,
            -- há poucos tempos negativos (erro de origem): viram nulo
            CASE WHEN try_cast(tempo_resposta AS int) >= 0
                 THEN try_cast(tempo_resposta AS int) END               AS tempo_resposta,
            trim(nome_fantasia)                                          AS empresa,
            segmento_de_mercado                                          AS segmento,
            area, assunto, grupo_problema, problema,
            como_comprou_contratou,
            upper(left(procurou_empresa, 1)) = 'S'                       AS procurou_empresa,  -- S/Sim/N/Não
            upper(left(respondida, 1)) = 'S'                             AS respondida,
            situacao,
            avaliacao_reclamacao,
            try_cast(nota_do_consumidor AS int)                          AS nota,
            coalesce(avaliacao_reclamacao IN ('Resolvida', 'Não Resolvida'), false) AS avaliada,
            CASE avaliacao_reclamacao WHEN 'Resolvida' THEN true
                                      WHEN 'Não Resolvida' THEN false END AS resolvida
        FROM limpo
    """)
    total, meses, empresas = con.execute(
        "SELECT count(*), count(DISTINCT mes), count(DISTINCT empresa) FROM reclamacoes").fetchone()
    # checagens: nenhuma data perdida na conversão e nota sempre entre 1 e 5
    assert con.execute("SELECT count(*) FROM reclamacoes WHERE data_finalizacao IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM reclamacoes WHERE nota NOT BETWEEN 1 AND 5").fetchone()[0] == 0
    print(f"{total:,} reclamações, {meses} meses, {empresas:,} empresas -> {BANCO.name}")
    con.close()


if __name__ == "__main__":
    extrair(baixar(int(sys.argv[1]) if len(sys.argv) > 1 else 12))
    carregar()
