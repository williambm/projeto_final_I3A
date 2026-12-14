"""Gráficos do consumo de IA por dia, modelo, projeto e sessão."""

import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import calculos
import codex_logs
import dados_demo
from litellm_client import ErroLiteLLM, LiteLLMClient

CUSTO, TOKENS = "Custo estimado", "Tokens"


def pasta_codex() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def provedor() -> str:
    return os.environ.get("CODEX_PROVEDOR", "UNESP")


@st.cache_data(ttl=60, show_spinner="Lendo os registros do Codex…")
def consultar_usos(pasta: str, nome_provedor: str, inicio: date, fim: date):
    return codex_logs.ler_usos(Path(pasta), inicio, fim, nome_provedor)


@st.cache_data(ttl=300, show_spinner="Consultando os preços…")
def consultar_precos(url: str):
    """A chave não é argumento nem fica no cache."""
    return LiteLLMClient(url, os.environ["UNESP_API_KEY"]).precos()


def limpar_cache():
    consultar_usos.clear()
    consultar_precos.clear()


def grafico(figura, descricao: str, altura: int = 380):
    figura.update_layout(height=altura, legend=dict(orientation="h", y=-0.25, title=None), margin=dict(t=30))
    st.plotly_chart(figura, width="stretch", alt=descricao)


def area_uso(demo: bool, url: str, hoje: date, orcamento, dados_orcamento: dict | None):
    st.subheader("Uso por dia e por modelo")
    st.caption("Origem: registros do Codex neste computador." if not demo else "Consumo fictício.")

    inicio_ciclo = None
    if dados_orcamento and dados_orcamento["inicio_ciclo"]:
        # data em UTC: o ciclo vira à meia-noite UTC, 21h do dia anterior em Brasília
        inicio_ciclo = dados_orcamento["inicio_ciclo"].date()
    periodos = {"Ciclo atual": inicio_ciclo or hoje.replace(day=1),
                "7 dias": hoje - timedelta(days=6), "30 dias": hoje - timedelta(days=29)}
    escolha = st.segmented_control("Período do uso", list(periodos), default="Ciclo atual", required=True)
    inicio = periodos[escolha]

    precos = {}
    if demo:
        usos, precos = dados_demo.usos(inicio, hoje), dados_demo.PRECOS
    else:
        usos = consultar_usos(str(pasta_codex()), provedor(), inicio, hoje)
        if os.environ.get("UNESP_API_KEY"):
            try:
                precos = consultar_precos(url)
            except ErroLiteLLM as erro:
                st.info(f"Sem preços, então os gráficos mostram só tokens. {erro}")

    if not usos:
        st.warning(f"Nenhum uso do Codex com o provedor {provedor()} no período.")
        return

    com_preco = [u for u in usos if u.modelo in precos]
    opcoes = [CUSTO, TOKENS] if com_preco else [TOKENS]
    medida_nome = st.segmented_control("Medida", opcoes, default=opcoes[0], required=True)
    em_dolar = medida_nome == CUSTO

    def medida(uso):
        return (calculos.custo(uso, precos) or 0.0) if em_dolar else uso.tokens

    def formato(numero):
        return calculos.dolares(numero) if em_dolar else calculos.compacto(numero)

    estimado = sum(calculos.custo(u, precos) for u in com_preco)
    entrada = sum(u.entrada for u in usos)
    colunas = st.columns(4)
    colunas[0].metric("Custo estimado", calculos.dolares(estimado) if com_preco else "—")
    colunas[1].metric("Tokens", calculos.compacto(sum(u.tokens for u in usos)))
    colunas[2].metric("Respostas do modelo", len(usos))
    colunas[3].metric("Entrada vinda do cache", f"{sum(u.cache for u in usos) / entrada:.0%}" if entrada else "—")

    sem_preco = sorted({u.modelo for u in usos} - set(precos))
    if com_preco and sem_preco:
        st.caption(f"Sem preço e fora do custo: {', '.join(sem_preco)}.")
    if com_preco and escolha == "Ciclo atual" and orcamento and orcamento.gasto > 0:
        st.caption(
            f"A estimativa equivale a {estimado / orcamento.gasto:.0%} do gasto registrado na chave. "
            "A diferença vem de uso fora deste Codex e de imprecisão nos preços."
        )

    dias = calculos.dias_do_periodo(inicio, hoje)
    modelos = list(calculos.agrupar(usos, lambda u: u.modelo, medida))
    cores = dict(zip(modelos, px.colors.qualitative.Safe * 3))
    por_dia = calculos.agrupar(usos, lambda u: (u.dia, u.modelo), medida)
    tabela_dia = pd.DataFrame(
        [{"Dia": f"{d:%d/%m}", "Modelo": m, medida_nome: v, "Valor": formato(v)} for (d, m), v in por_dia.items()]
    )
    figura = px.bar(tabela_dia, x="Dia", y=medida_nome, color="Modelo", color_discrete_map=cores,
                    category_orders={"Modelo": modelos}, custom_data=["Modelo", "Valor"])
    figura.update_traces(hovertemplate="%{customdata[0]}<br>%{x}: %{customdata[1]}<extra></extra>")
    figura.update_xaxes(type="category", categoryorder="array", categoryarray=[f"{d:%d/%m}" for d in dias])
    if em_dolar and orcamento and orcamento.limite and inicio_ciclo and orcamento.renova_em:
        ritmo = orcamento.limite / max((orcamento.renova_em.date() - inicio_ciclo).days, 1)
        figura.add_hline(y=ritmo, line_dash="dash", line_color="#E8590C",
                         annotation_text=f"cabe no orçamento: {calculos.dolares(ritmo)}/dia")
    st.markdown("**Por dia**")
    grafico(figura, "Consumo diário empilhado por modelo", 440)

    def barras(titulo, totais, descricao):
        itens = list(totais.items())[:10]
        dados = pd.DataFrame([{titulo: n, medida_nome: v, "Valor": formato(v)} for n, v in itens])
        figura = px.bar(dados, x=medida_nome, y=titulo, orientation="h", text="Valor")
        figura.update_yaxes(autorange="reversed", title=None)
        st.markdown(f"**Por {titulo.lower()}**")
        grafico(figura, descricao, 130 + 40 * len(itens))

    esquerda, direita = st.columns(2)
    with esquerda:
        barras("Modelo", calculos.agrupar(usos, lambda u: u.modelo, medida), "Consumo total por modelo")
    with direita:
        barras("Projeto", calculos.agrupar(usos, lambda u: u.projeto, medida), "Consumo total por pasta de projeto")

    partes = {"Entrada nova": lambda u: u.entrada - u.cache, "Entrada em cache": lambda u: u.cache,
              "Saída": lambda u: u.saida}
    composicao = pd.DataFrame(
        [{"Dia": f"{d:%d/%m}", "Tipo": nome, "Tokens": sum(f(u) for u in usos if u.dia == d)}
         for d in dias for nome, f in partes.items()]
    )
    figura = px.bar(composicao, x="Dia", y="Tokens", color="Tipo", color_discrete_sequence=px.colors.qualitative.Safe)
    figura.update_xaxes(type="category")
    st.markdown("**Tipo de token por dia**")
    grafico(figura, "Tokens diários separados em entrada nova, entrada em cache e saída")

    st.markdown("**Sessões que mais consumiram**")
    st.dataframe(
        pd.DataFrame(
            [{"Início": f"{s['dia']:%d/%m}", "Projeto": s["projeto"], "Modelo principal": s["modelo"],
              "Respostas": s["respostas"], "Tokens": calculos.compacto(s["tokens"]),
              medida_nome if em_dolar else "Total": formato(s["total"])}
             for s in calculos.sessoes(usos, medida)[:8]]
        ),
        hide_index=True, width="stretch", alt="As oito sessões de maior consumo no período",
    )

    st.markdown("**Ideias sobre o seu uso**")
    st.markdown("\n".join(f"- {frase}" for frase in calculos.ideias(usos, precos)).replace("$", "\\$"))

    with st.expander("Como o uso é calculado"):
        st.markdown(
            "- **Tokens:** o Codex registra, a cada resposta, os tokens de entrada, de cache, de saída "
            "e de raciocínio. Eventos repetidos são contados uma vez.\n"
            "- **Custo estimado:** entrada nova × preço de entrada + cache × preço de cache + saída × "
            "preço de saída. Os preços vêm de `/model/info` do LiteLLM. Não é a cobrança oficial.\n"
            "- **Alcance:** só o Codex deste computador, nas sessões do provedor configurado. O "
            "**Gasto no ciclo**, no alto, inclui qualquer uso da chave.\n"
            "- **Privacidade:** dos registros saem só data, modelo, pasta do projeto, sessão e "
            "contagens. As conversas não são exibidas nem enviadas, e nada é gravado."
        )
