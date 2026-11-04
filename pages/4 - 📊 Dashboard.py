import streamlit as st
import pandas as pd
import psycopg2
import plotly_express as px
import datetime
import calendar


st.set_page_config(page_title="ERP MODELO", page_icon="📊", layout="wide",initial_sidebar_state="collapsed")

with open("style.css") as f:
    st.markdown(f'<style>{f.read()}</style>',unsafe_allow_html=True)

st.subheader("Live Dashboard",anchor=False)


card1, card2, card3, card4, card6, card7, = st.columns([2,2,2,2,1,1])
col1, col2 = st.columns(2)
col3, col4= st.columns(2)
st.divider()


# -------------------------------------------------------------------------------------------------------
# SELECT CARREGAR DATAFRAME

consulta = """
SELECT 
    v."PEDIDO",
    v."SKU_CLIENTE",
    v."EMISSAO",
    v."PARENT",
    p."DESCRICAO",
    p."CATEGORIA",
    v."QTD",
    v."VR_UNIT",
    v."STATUS",
    c."CLIENTE",
    c."REP"
FROM 
    public.tb_venda AS v
LEFT JOIN (
    SELECT DISTINCT ON ("PARENT") "PARENT", "DESCRICAO", "CATEGORIA"
    FROM public.tb_produto
    ORDER BY "PARENT"
) AS p ON v."PARENT" = p."PARENT"
LEFT JOIN public.tb_cliente AS c ON v."SKU_CLIENTE" = c."SKU_CLIENTE";
"""

# -------------------------------------------------------------------------------------------------------

@st.cache_data
def load_data():
    host = 'ep-long-salad-aczix9aa-pooler.sa-east-1.aws.neon.tech'
    database = 'webstore_b2b'
    user = 'webstore_b2b_owner'
    password = 'npg_iYEzyaTLg4f8'
    port = '5432'

    try:
        conn = psycopg2.connect(
            host=host,
            database=database,
            user=user,
            password=password,
            port=port
        )        
      
        query = consulta
        
        df = pd.read_sql_query(query, conn)
    except Exception as e:
        st.write(f"Erro ao conectar: {e}")
    

    if conn:
        conn.close()
    return df

# ----------------------------------------------------------------------------------
# ETL
@st.cache_resource
def etl_data():
    df = load_data()
    df['EMISSAO'] = pd.to_datetime(df['EMISSAO'])
    df["Ano"] = df["EMISSAO"].dt.year
    df["Mês"] = df["EMISSAO"].dt.month
    df["Dia"] = df["EMISSAO"].dt.day
    df = df.sort_values("Ano",ascending=False)
    return df

df = etl_data()
mes = datetime.datetime.now().month
meses = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
# ----------------------------------------------------------------------------------
# filtros dash


with card6:
    filtro_ano = st.selectbox("Ano",df["Ano"].unique())
        
with card7:
    filtro_mes = st.selectbox("Mês",meses,index=mes-1)
        

@st.cache_data
def load_dashboard_data(ano, mes):
    df_filtrado = etl_data()
    df_filtrado = df_filtrado.loc[
        (df_filtrado["Ano"] == ano) & (df_filtrado["Mês"] == mes)
    ].copy()
    df_filtrado["TOTAL"] = df_filtrado["QTD"] * df_filtrado["VR_UNIT"]

    qtd_pedidos = df_filtrado["PEDIDO"].nunique()
    total = df_filtrado["TOTAL"].sum()
    ticket_medio = total / qtd_pedidos if qtd_pedidos else 0
    qtd_clientes = df_filtrado["CLIENTE"].nunique()

    dias_no_mes = calendar.monthrange(int(ano), int(mes))[1]
    df_linha = (
        df_filtrado.groupby("Dia")["TOTAL"]
        .sum()
        .reindex(range(1, dias_no_mes + 1), fill_value=0)
        .rename_axis("Dia")
        .reset_index(name="TOTAL")
    )
    df_categoria = df_filtrado.groupby("CATEGORIA")["TOTAL"].sum().reset_index()
    df_categoria = df_categoria.sort_values(by="TOTAL", ascending=True)

    df_tb = df_filtrado.groupby(["CLIENTE", "REP"])["TOTAL"].sum().reset_index()
    df_tb = df_tb.sort_values(by="TOTAL", ascending=False)
    df_tb["TOTAL"] = df_tb["TOTAL"].apply(lambda x: f'R$ {x:,.2f}')

    df_produto = df_filtrado.groupby("DESCRICAO")["QTD"].sum().reset_index()
    df_produto = df_produto.sort_values(by="QTD", ascending=False)

    graficocolunas = px.bar(
        df_linha, x="Dia", y="TOTAL", color_discrete_sequence=["#0B1548"]
    )
    graficocolunas.update_yaxes(showgrid=False, visible=True, title="")
    graficocolunas.update_xaxes(
        tickmode="linear", tick0=1, dtick=1, automargin=True
    )
    graficocolunas.update_traces(showlegend=False)
    graficocolunas.layout.xaxis.fixedrange = True
    graficocolunas.layout.yaxis.fixedrange = True

    grafico_barras = px.bar(
        df_categoria,
        x="TOTAL",
        y="CATEGORIA",
        orientation="h",
        color_discrete_sequence=["#0B1548"],
        text=df_categoria["TOTAL"].apply(lambda x: f'R$ {x:,.2f}'),
    )
    grafico_barras.update_yaxes(showgrid=False, visible=True, title="")
    grafico_barras.update_traces(
        showlegend=False,
        textfont=dict(size=15, color="#555B7A"),
        textposition="outside",
    )
    grafico_barras.layout.xaxis.fixedrange = True
    grafico_barras.layout.yaxis.fixedrange = True

    return (
        qtd_pedidos,
        total,
        ticket_medio,
        qtd_clientes,
        graficocolunas,
        grafico_barras,
        df_tb,
        df_produto,
    )


(
    qtd_pedidos,
    total,
    ticket_medio,
    qtd_clientes,
    graficocolunas,
    grafico_barras,
    df_tb,
    df_produto,
) = load_dashboard_data(filtro_ano, meses.index(filtro_mes) + 1)


# --------------------------------------------------------------------------------------

with card1:
    st.metric("Valor Vendido",f"💰R$ {total:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))
        
with card2:
        
    st.metric("QTD Pedidos",f"📄{qtd_pedidos:,.0f}".replace(',', 'X').replace('.', ',').replace('X', '.'))   
        
with card3:
    st.metric("Ticket Médio", f"📈R$ {ticket_medio:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))   
    
with card4:
    st.metric("QTD Clientes",f'👔{qtd_clientes:,.0f}'.replace(',', 'X').replace('.', ',').replace('X', '.'))

# with card5:
#     st.metric("Tx Cancelamentos", f"🔴{tx_cancelamento:.2f}%")
        
# ---------------------------------------------------------------------------------------------------------
#GRAFICOS

with col4:
    st.subheader("Valor Vendido Por Categoria",anchor=False)
    st.plotly_chart(grafico_barras,use_container_width=True)


with col1:
    st.subheader(f"Faturamento Diário {filtro_mes} de {filtro_ano}",anchor=False)
    st.plotly_chart(graficocolunas,use_container_width=True)
        
with col3:
    st.subheader("Ranking De Produtos",anchor=False)
    st.dataframe(df_produto,use_container_width=True,hide_index=True)
        

with col2:
    st.subheader("Valor Vendido Por Clientes",anchor=False)
    # st.plotly_chart(dispersao_chart,use_container_width=True)
    st.dataframe(df_tb,use_container_width=True,hide_index=True)


if st.button("🔁 Atualizar"):
    st.cache_data.clear()
    st.rerun()
    

# ---------------------------------------------------------------------------------------------------------
# estilizacao

style1 = """
    <style>
    [data-testid="stColumn"]
    {
    background-color: #ffffff;
    padding: 0.5vw 1vw;
    border-radius: 15px;
    box-shadow: 5px 3px 5px rgba(0, 0, 0, 0.3);
    }
    </style>
"""
st.markdown(style1, unsafe_allow_html=True)


style4 = """
    <style>
    [data-testid="stMetricValue"]
    {
    margin-top: 0.4vw;
    }
    </style>
"""
st.markdown(style4, unsafe_allow_html=True)
