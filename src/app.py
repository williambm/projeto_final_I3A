"""Painel de Horas GitLab.

    streamlit run src/app.py              # dados reais, token em GITLAB_TOKEN
    streamlit run src/app.py -- --demo    # dados fictícios
"""

import os
import sys
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import calculos
import dados_demo
from calculos import duracao
from gitlab_client import FUSO, ErroGitLab, GitLabClient

DEMO = "--demo" in sys.argv
URL = os.environ.get("GITLAB_URL", "https://git.unesp.br")


@st.cache_data(ttl=300, show_spinner="Consultando o GitLab…")
def consultar(url: str, inicio: date, fim: date):
    """Cache apenas em memória. O token não é argumento nem fica no cache."""
    cliente = GitLabClient(url, os.environ["GITLAB_TOKEN"])
    lancamentos, projetos = cliente.timelogs(cliente.usuario(), inicio, fim)
    return lancamentos, cliente.atividades(inicio, fim, projetos)


def selecionar_periodo(hoje: date) -> tuple[date, date]:
    atalho = st.sidebar.radio("Período", ["Hoje", "Esta semana", "Este mês", "Personalizado"])
    if atalho == "Hoje":
        return hoje, hoje
    if atalho == "Esta semana":
        return hoje - timedelta(days=hoje.weekday()), hoje
    if atalho == "Este mês":
        return hoje.replace(day=1), hoje
    inicio = st.sidebar.date_input("Data inicial", hoje - timedelta(days=6), max_value=hoje, format="DD/MM/YYYY")
    fim = st.sidebar.date_input("Data final", hoje, max_value=hoje, format="DD/MM/YYYY")
    return inicio, fim


def grafico_barras(lancamentos, inicio, fim, meta):
    dados = pd.DataFrame(
        [
            {"Dia": f"{dia:%d/%m}", "Task": nome.replace("<", "‹"), "Horas": seg / 3600, "Tempo": duracao(seg)}
            for dia, nome, seg in calculos.barras_por_task(lancamentos)
        ]
    )
    figura = px.bar(
        dados, x="Dia", y="Horas", color="Task",
        custom_data=["Task", "Tempo"], color_discrete_sequence=px.colors.qualitative.Safe,
    )
    figura.update_traces(hovertemplate="%{customdata[0]}<br>%{x}: %{customdata[1]}<extra></extra>")
    dias = [f"{dia:%d/%m}" for dia in calculos.dias_do_periodo(inicio, fim)]
    figura.update_xaxes(type="category", categoryorder="array", categoryarray=dias, range=[-0.5, len(dias) - 0.5])
    # cor visível nos temas claro e escuro
    figura.add_hline(y=meta / 3600, line_dash="dash", line_color="#E8590C", annotation_text=f"meta {duracao(meta)}")
    maior = max(calculos.total_por_dia(lancamentos, inicio, fim).values())
    figura.update_yaxes(range=[min(0, dados["Horas"].min()), max(maior, meta, 3600) / 3600 * 1.15])
    figura.update_layout(barmode="relative", legend=dict(orientation="h", y=-0.2), height=480)
    return figura


def grafico_pizza(totais: dict):
    dados = pd.DataFrame(
        [{"Projeto": p, "Horas": s / 3600, "Tempo": duracao(s)} for p, s in totais.items()]
    )
    figura = px.pie(
        dados, names="Projeto", values="Horas", custom_data=["Tempo"],
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    figura.update_traces(
        textinfo="percent",
        hovertemplate="%{label}<br>%{customdata[0]} (%{percent})<extra></extra>",
    )
    return figura


def tabela(linhas: list[dict]):
    dados = pd.DataFrame(linhas)
    if dados["Link"].isna().all():  # sem links, como na demonstração
        dados = dados.drop(columns="Link")
    st.dataframe(
        dados, hide_index=True, width="stretch",
        column_config={"Link": st.column_config.LinkColumn("Link", display_text="abrir")},
    )


def main():
    st.set_page_config(page_title="Painel de Horas", page_icon="⏱️", layout="wide")
    st.title("⏱️ Painel de Horas")
    if DEMO:
        st.info("Modo demonstração: todos os dados são fictícios.")

    hoje = datetime.now(FUSO).date()
    inicio, fim = selecionar_periodo(hoje)
    meta = int(st.sidebar.number_input("Meta diária (horas)", 0.0, 24.0, 8.0, 0.5) * 3600)
    if st.sidebar.button("Atualizar dados"):
        consultar.clear()

    if inicio > fim:
        st.error("A data inicial é posterior à data final.")
        return

    if DEMO:
        lancamentos, atividades = dados_demo.gerar(inicio, fim)
    else:
        if not os.environ.get("GITLAB_TOKEN"):
            st.error(
                "A variável de ambiente GITLAB_TOKEN não está definida. "
                "Defina-a com um token de escopo read_api, abra um novo terminal e execute de novo."
            )
            return
        try:
            lancamentos, atividades = consultar(URL, inicio, fim)
        except ErroGitLab as erro:
            st.error(str(erro))
            return

    st.caption(f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
    resumo = calculos.resumo(lancamentos, inicio, fim, meta)
    colunas = st.columns(4)
    colunas[0].metric("Horas lançadas", duracao(resumo["lancado"]))
    colunas[1].metric("Meta do período", duracao(resumo["meta"]))
    colunas[2].metric("Saldo", duracao(resumo["saldo"]))
    colunas[3].metric("Dias abaixo da meta", resumo["dias_abaixo"])

    if lancamentos:
        st.subheader("Horas por dia e task")
        st.plotly_chart(grafico_barras(lancamentos, inicio, fim, meta), width="stretch")

        totais = calculos.total_por_projeto(lancamentos)
        if totais:
            st.subheader("Alocação por projeto")
            st.plotly_chart(grafico_pizza(totais), width="stretch")

        st.subheader("Lançamentos")
        tabela(
            [
                {
                    "Data": f"{x.dia:%d/%m/%Y}",
                    "Projeto": x.projeto,
                    "Task": f"{x.item.marca}{x.item.iid} {x.item.titulo}" if x.item else calculos.SEM_TASK,
                    "Tempo": duracao(x.segundos),
                    "Descrição": x.descricao,
                    "Link": (x.item.url or None) if x.item else None,
                }
                for x in sorted(lancamentos, key=lambda x: x.dia)
            ]
        )
    else:
        st.warning("Nenhuma hora lançada no período.")

    st.subheader("Atividade sem apontamento")
    faltando = calculos.pendencias(atividades, lancamentos)
    if faltando:
        tabela(
            [
                {
                    "Data": f"{a.dia:%d/%m/%Y}",
                    "Projeto": a.item.projeto,
                    "Task": f"{a.item.marca}{a.item.iid} {a.item.titulo}".strip(),
                    "Link": a.item.url or None,
                }
                for a in faltando
            ]
        )
    else:
        st.success("Nenhuma pendência encontrada nas atividades do período.")


main()
