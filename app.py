"""
Dashboard · Consumo de energia de unidades consumidoras (Grupo 9 · Projeto 2 · PVD)

Perguntas de pesquisa
  P1. Como o consumo varia ao longo do ano e o quanto a temperatura explica essa sazonalidade em cada classe?
  P2. Quanto custa o kWh em cada classe e como o reajuste de abril/2025 e as bandeiras tarifárias o alteram?
  P3. A geração solar está crescendo e quanto ela reduz o consumo medido na rede?
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# ───────────────────────────── Configuração ─────────────────────────────
st.set_page_config(
    page_title="Consumo de Energia · Grupo 9",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_PATH = Path(__file__).parent / "data" / "consumo_energia.csv"
REAJUSTE = pd.Timestamp("2025-04-01")
LIMITE_FP = 0.92
FATURA_MINIMA = 30.0

CLASSES = ["residencial", "comercial", "industrial", "rural"]
CLASSE_NOME = {c: c.capitalize() for c in CLASSES}
COR_CLASSE = {  # mesma cor para a mesma classe em TODOS os gráficos
    "Residencial": "#2563EB",
    "Comercial": "#F97316",
    "Industrial": "#7C3AED",
    "Rural": "#0D9488",
}
BANDEIRAS = ["verde", "amarela", "vermelha_1", "vermelha_2"]
BAND_NOME = {"verde": "Verde", "amarela": "Amarela", "vermelha_1": "Vermelha 1", "vermelha_2": "Vermelha 2"}
COR_BAND = {"Verde": "#22C55E", "Amarela": "#EAB308", "Vermelha 1": "#EF4444", "Vermelha 2": "#991B1B"}
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
COR_TEXTO = "#0F172A"
COR_SUAVE = "#64748B"
COR_GRADE = "#E2E8F0"


def num(x, dec=0):
    """Formata número no padrão brasileiro (1.234,5)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mes_label(d):
    d = pd.Timestamp(d)
    return f"{MESES[d.month - 1]}/{d.year}"


# ───────────────────────────── Dados ─────────────────────────────
@st.cache_data(show_spinner="Carregando dados…")
def carregar() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["mes_referencia"])

    # Rótulos legíveis e flags
    df["classe_nome"] = df["classe"].map(CLASSE_NOME)
    df["bandeira_nome"] = df["bandeira_tarifaria"].map(BAND_NOME)
    df["solar"] = df["geracao_solar"].eq("sim")
    df["mes_num"] = df["mes_referencia"].dt.month
    df["fp_baixo"] = df["fator_potencia"] < LIMITE_FP
    df["fatura_minima"] = df["valor_fatura_reais"] <= FATURA_MINIMA
    df["ponta_pct"] = df["consumo_ponta_kwh"] / df["consumo_kwh"] * 100

    # Índice de consumo (100 = média da própria unidade, no mesmo estado solar):
    # remove o efeito de porte da unidade e a queda causada pela instalação solar,
    # deixando visível só a variação sazonal.
    base = df.groupby(["codigo_unidade", "solar"])["consumo_kwh"].transform("mean")
    df["indice_consumo"] = df["consumo_kwh"] / base * 100

    # Referência de mercado: média da classe no mês entre unidades SEM solar.
    # Usada para medir o efeito da geração solar descontando sazonalidade e reajuste.
    ref = (
        df[~df["solar"]]
        .groupby(["classe", "mes_referencia"])[["consumo_kwh", "valor_fatura_reais"]]
        .mean()
        .rename(columns={"consumo_kwh": "ref_kwh", "valor_fatura_reais": "ref_valor"})
    )
    df = df.join(ref, on=["classe", "mes_referencia"])
    df["consumo_rel"] = df["consumo_kwh"] / df["ref_kwh"]
    df["valor_rel"] = df["valor_fatura_reais"] / df["ref_valor"]
    return df


def tarifa_mensal(d: pd.DataFrame) -> pd.DataFrame:
    """Tarifa efetiva = Σ fatura ÷ Σ kWh, por mês e classe (sem faturas no piso de R$ 30)."""
    t = d[~d["fatura_minima"]]
    g = (
        t.groupby(["mes_referencia", "classe_nome"])
        .agg(valor=("valor_fatura_reais", "sum"), kwh=("consumo_kwh", "sum"))
        .reset_index()
    )
    g["tarifa"] = g["valor"] / g["kwh"]
    return g


df_all = carregar()
BAND_MES = df_all.groupby("mes_referencia")["bandeira_nome"].first()

# tarifa-base (bandeira verde) por classe e antes/depois do reajuste — calculada na base completa
_tm = tarifa_mensal(df_all)
_tm["bandeira"] = _tm["mes_referencia"].map(BAND_MES)
_tm["pos"] = _tm["mes_referencia"] >= REAJUSTE
TARIFA_BASE = _tm[_tm["bandeira"] == "Verde"].groupby(["classe_nome", "pos"])["tarifa"].mean()

# ───────────────────────────── Estilo ─────────────────────────────
st.markdown(
    """
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1500px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.hero {background: linear-gradient(120deg, #0F172A 0%, #1E3A8A 60%, #2563EB 100%);
       color: white; padding: 1.4rem 1.8rem; border-radius: 16px; margin-bottom: 1rem;}
.hero h1 {color: white; margin: 0; font-size: 1.9rem; padding: 0;}
.hero p {color: #CBD5E1; margin: .3rem 0 0 0; font-size: .98rem;}
.kpi {background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: .9rem 1.1rem;
      box-shadow: 0 1px 2px rgba(15,23,42,.04); height: 100%;}
.kpi .lbl {font-size: .78rem; text-transform: uppercase; letter-spacing: .05em; color: #64748B; font-weight: 600;}
.kpi .val {font-size: 1.85rem; font-weight: 700; color: #0F172A; line-height: 1.25;}
.kpi .sub {font-size: .8rem; color: #64748B;}
.q {background: #EFF6FF; border-left: 5px solid #2563EB; padding: .8rem 1.1rem; border-radius: 8px; margin: .4rem 0 1rem 0;}
.q b {color: #1E3A8A;}
.ans {background: white; border: 1px solid #E2E8F0; border-left: 5px solid #16A34A; border-radius: 10px;
      padding: .9rem 1.2rem; margin-top: .6rem;}
.ans h4 {margin: 0 0 .4rem 0; color: #166534; font-size: 1rem;}
.ans ul {margin: 0; padding-left: 1.2rem;}
.ans li {margin-bottom: .25rem;}
.note {color: #64748B; font-size: .82rem;}
[data-testid="stSidebar"] {background: white; border-right: 1px solid #E2E8F0;}
button[data-baseweb="tab"] {font-weight: 600;}
</style>
""",
    unsafe_allow_html=True,
)


def kpi(col, rotulo, valor, sub=""):
    col.markdown(
        f'<div class="kpi"><div class="lbl">{rotulo}</div><div class="val">{valor}</div>'
        f'<div class="sub">{sub}</div></div>',
        unsafe_allow_html=True,
    )


def pergunta(texto):
    st.markdown(f'<div class="q"><b>Pergunta de pesquisa:</b> {texto}</div>', unsafe_allow_html=True)


def resposta(itens):
    lis = "".join(f"<li>{i}</li>" for i in itens)
    st.markdown(f'<div class="ans"><h4>O que os dados respondem</h4><ul>{lis}</ul></div>', unsafe_allow_html=True)


def estilo(fig, titulo, x=None, y=None, altura=420, legenda=True):
    fig.update_layout(
        title=dict(text=f"<b>{titulo}</b>", x=0, xanchor="left", font=dict(size=16, color=COR_TEXTO)),
        height=altura,
        margin=dict(l=10, r=10, t=70, b=10),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=COR_TEXTO),
        separators=",.",
        showlegend=legenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(title=x, showgrid=False, linecolor=COR_GRADE, zeroline=False)
    fig.update_yaxes(title=y, gridcolor=COR_GRADE, zeroline=False)
    return fig


def mostrar(fig):
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


# ───────────────────────────── Sidebar · filtros ─────────────────────────────
st.sidebar.markdown("### ⚡ Filtros")
meses_disp = sorted(df_all["mes_referencia"].unique())
meses_disp = [pd.Timestamp(m) for m in meses_disp]
ini, fim = st.sidebar.select_slider(
    "Período (intervalo de meses)",
    options=meses_disp,
    value=(meses_disp[0], meses_disp[-1]),
    format_func=mes_label,
)
classes_sel = st.sidebar.multiselect(
    "Classe de consumo", list(CLASSE_NOME.values()), default=list(CLASSE_NOME.values())
)
regionais_sel = st.sidebar.multiselect(
    "Regional", sorted(df_all["regional"].unique()), default=sorted(df_all["regional"].unique())
)
st.sidebar.markdown("---")
st.sidebar.caption(
    "Os filtros valem para **todo** o painel: indicadores, gráficos, respostas e tabela. "
    "As frases em *“O que os dados respondem”* são recalculadas a cada filtro."
)

d = df_all[
    (df_all["mes_referencia"] >= ini)
    & (df_all["mes_referencia"] <= fim)
    & (df_all["classe_nome"].isin(classes_sel))
    & (df_all["regional"].isin(regionais_sel))
]

# ───────────────────────────── Cabeçalho ─────────────────────────────
st.markdown(
    """
<div class="hero">
  <h1>⚡ Consumo de energia elétrica: clima, tarifa e geração solar</h1>
  <p>Faturamento mensal de 2.000 unidades consumidoras de uma distribuidora · jan/2024 – dez/2025 · 48.000 faturas</p>
</div>
""",
    unsafe_allow_html=True,
)

if d.empty:
    st.warning("Nenhuma fatura corresponde aos filtros escolhidos. Amplie a seleção na barra lateral.")
    st.stop()

# ───────────────────────────── Big numbers ─────────────────────────────
t_ok = d[~d["fatura_minima"]]
tarifa_media = t_ok["valor_fatura_reais"].sum() / t_ok["consumo_kwh"].sum()
n_meses = d["mes_referencia"].nunique()
pct_solar_fim = d[d["mes_referencia"] == d["mes_referencia"].max()]["solar"].mean() * 100

c1, c2, c3, c4, c5 = st.columns(5)
kpi(c1, "Unidades consumidoras", num(d["codigo_unidade"].nunique()), f"{num(len(d))} faturas · {n_meses} meses")
kpi(c2, "Consumo total", f"{num(d['consumo_kwh'].sum() / 1e6, 1)} GWh", f"{num(d['consumo_kwh'].sum() / 1e6 / n_meses, 2)} GWh por mês")
kpi(c3, "Faturamento total", f"R$ {num(d['valor_fatura_reais'].sum() / 1e6, 1)} mi", f"R$ {num(d['valor_fatura_reais'].mean(), 0)} por fatura")
kpi(c4, "Tarifa efetiva média", f"R$ {num(tarifa_media, 3)}", "por kWh · Σ fatura ÷ Σ kWh, sem o piso de R$ 30")
kpi(c5, "Unidades com solar", f"{num(pct_solar_fim, 1)}%", f"no último mês do período ({mes_label(d['mes_referencia'].max())})")
st.write("")

tab1, tab2, tab3, tab4 = st.tabs(
    ["🌡️  P1 · Sazonalidade e clima", "💰  P2 · Tarifa e bandeiras", "☀️  P3 · Geração solar", "📊  Estatísticas e metodologia"]
)

# ═════════════════════════════ P1 ═════════════════════════════
with tab1:
    pergunta(
        "Como o consumo varia ao longo do ano em cada classe e <b>quanto a temperatura explica</b> essa sazonalidade?"
    )

    # Gráfico 1 · área empilhada + temperatura (eixo secundário)
    mensal = d.groupby(["mes_referencia", "classe_nome"])["consumo_kwh"].sum().div(1e6).reset_index()
    temp_mes = d.groupby("mes_referencia")["temperatura_media_mes"].mean().reset_index()
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = mensal[mensal["classe_nome"] == cl]
        fig.add_trace(
            go.Scatter(
                x=s["mes_referencia"], y=s["consumo_kwh"], name=cl, stackgroup="1", mode="lines",
                line=dict(width=0.8, color=COR_CLASSE[cl]), fillcolor=COR_CLASSE[cl],
                hovertemplate="%{y:,.2f} GWh",
            ),
            secondary_y=False,
        )
    fig.add_trace(
        go.Scatter(
            x=temp_mes["mes_referencia"], y=temp_mes["temperatura_media_mes"], name="Temperatura média (eixo dir.)",
            mode="lines+markers", line=dict(color=COR_TEXTO, width=2, dash="dot"), marker=dict(size=5),
            hovertemplate="%{y:.1f} °C",
        ),
        secondary_y=True,
    )
    estilo(fig, "1 · Consumo mensal faturado por classe e temperatura média", x="Mês de referência", y="Consumo (GWh/mês)")
    fig.update_yaxes(title_text="Temperatura média (°C)", secondary_y=True, showgrid=False, range=[10, 32], tickvals=[10, 15, 20, 25, 30], tickformat=".0f")
    fig.update_layout(hovermode="x unified")
    mostrar(fig)

    col_a, col_b = st.columns([1.15, 1])

    # Gráfico 2 · heatmap classe × mês do ano
    hm = d.pivot_table(index="classe_nome", columns="mes_num", values="indice_consumo", aggfunc="mean")
    hm = hm.reindex(index=[c for c in CLASSE_NOME.values() if c in hm.index], columns=range(1, 13))
    fig = go.Figure(
        go.Heatmap(
            z=hm.values, x=MESES, y=hm.index, zmin=60, zmax=140, zmid=100,
            colorscale="RdBu_r", text=np.round(hm.values, 0), texttemplate="%{text:.0f}",
            colorbar=dict(title="Índice", thickness=12),
            hovertemplate="%{y} · %{x}<br>Índice: %{z:.1f}<extra></extra>",
            xgap=2, ygap=2,
        )
    )
    estilo(fig, "2 · Sazonalidade: índice de consumo por mês do ano", x="Mês do ano", y=None, altura=380, legenda=False)
    fig.update_yaxes(autorange="reversed")
    with col_a:
        mostrar(fig)
        st.caption("Índice 100 = consumo médio da própria unidade. Vermelho = acima do normal, azul = abaixo.")

    # Gráfico 3 · resposta à temperatura
    bins = np.arange(16, 31, 2)
    dt = d.assign(faixa=pd.cut(d["temperatura_media_mes"], bins, right=False))
    resp = (
        dt.groupby(["classe_nome", "faixa"], observed=True)["indice_consumo"]
        .agg(["mean", "size"])
        .reset_index()
    )
    resp = resp[resp["size"] >= 50]
    resp["temp"] = resp["faixa"].apply(lambda i: i.left + 1)
    fig = go.Figure()
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = resp[resp["classe_nome"] == cl]
        fig.add_trace(
            go.Scatter(
                x=s["temp"], y=s["mean"], name=cl, mode="lines+markers",
                line=dict(color=COR_CLASSE[cl], width=3), marker=dict(size=8),
                hovertemplate="%{x:.0f} °C · índice %{y:.0f}",
            )
        )
    fig.add_hline(y=100, line_dash="dot", line_color=COR_SUAVE)
    estilo(fig, "3 · Como o consumo responde à temperatura", x="Temperatura média do mês na regional (°C, faixas de 2 °C)", y="Índice de consumo (100 = média da unidade)", altura=380)
    fig.update_layout(hovermode="x unified")
    with col_b:
        mostrar(fig)
        st.caption("Cada ponto agrupa faturas na faixa de temperatura (ponto médio da faixa).")

    # Resposta dinâmica
    itens = []
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = d[d["classe_nome"] == cl]
        slope = np.polyfit(s["temperatura_media_mes"], s["indice_consumo"], 1)[0]
        if abs(slope) < 1.0:
            txt = f"<b>{cl}:</b> praticamente <b>insensível</b> à temperatura ({num(abs(slope), 1)} p.p. por °C)."
        elif slope > 0:
            txt = f"<b>{cl}:</b> consumo <b>sobe ≈ {num(slope, 1)} p.p. a cada +1 °C</b> — pico no verão, coerente com climatização."
        else:
            txt = f"<b>{cl}:</b> consumo <b>cai ≈ {num(abs(slope), 1)} p.p. a cada +1 °C</b> — pico no inverno, oposto ao urbano."
        itens.append(txt)
    if "Industrial" in classes_sel:
        ind = d[d["classe_nome"] == "Industrial"]
        dez = ind[ind["mes_num"] == 12]["consumo_kwh"].mean()
        res = ind[ind["mes_num"] != 12]["consumo_kwh"].mean()
        if not np.isnan(dez) and res > 0:
            itens.append(
                f"<b>Indústria:</b> a temperatura não explica a oscilação, mas <b>dezembro cai {num((1 - dez / res) * 100, 0)}%</b> "
                "abaixo dos demais meses (paradas de fim de ano) — um padrão de calendário, não de clima."
            )
    part = d.groupby("classe_nome")["consumo_kwh"].sum()
    if len(part) > 1:
        top = part.idxmax()
        itens.append(f"<b>Peso na rede:</b> a classe {top} responde por <b>{num(part.max() / part.sum() * 100, 0)}%</b> do consumo selecionado.")
    resposta(itens)

# ═════════════════════════════ P2 ═════════════════════════════
with tab2:
    pergunta(
        "Quanto custa o kWh em cada classe e <b>como o reajuste de abril/2025 e as bandeiras tarifárias</b> o alteram?"
    )

    tm = tarifa_mensal(d)
    tm["bandeira"] = tm["mes_referencia"].map(BAND_MES)
    tm["pos"] = tm["mes_referencia"] >= REAJUSTE
    tm["base"] = [TARIFA_BASE.get((c, p), np.nan) for c, p in zip(tm["classe_nome"], tm["pos"])]
    tm["adicional"] = tm["tarifa"] - tm["base"]
    tm["delta_pct"] = tm["adicional"] / tm["base"] * 100

    # Gráfico 4 · linha da tarifa com faixas de bandeira
    fig = go.Figure()
    for m in sorted(tm["mes_referencia"].unique()):
        m = pd.Timestamp(m)
        b = BAND_MES[m]
        fig.add_vrect(
            x0=m - pd.Timedelta(days=15), x1=m + pd.Timedelta(days=15),
            fillcolor=COR_BAND[b], opacity=0.16 if b != "Verde" else 0.05, line_width=0, layer="below",
        )
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = tm[tm["classe_nome"] == cl]
        fig.add_trace(
            go.Scatter(
                x=s["mes_referencia"], y=s["tarifa"], name=cl, mode="lines+markers",
                line=dict(color=COR_CLASSE[cl], width=3), marker=dict(size=6),
                hovertemplate="R$ %{y:.3f}/kWh",
            )
        )
    if ini <= REAJUSTE <= fim:
        fig.add_shape(type="line", x0=REAJUSTE - pd.Timedelta(days=15), x1=REAJUSTE - pd.Timedelta(days=15), yref="paper", y0=0, y1=1,
                      line=dict(color=COR_TEXTO, dash="dash", width=1.5))
        fig.add_annotation(x=REAJUSTE - pd.Timedelta(days=15), yref="paper", y=1.0, text="Reajuste tarifário<br>(abr/2025)",
                           showarrow=False, xanchor="left", yanchor="top", font=dict(size=11), bgcolor="rgba(255,255,255,.8)")
    estilo(fig, "4 · Tarifa efetiva por classe ao longo do tempo (faixas coloridas = bandeira do mês)",
           x="Mês de referência", y="Tarifa efetiva (R$/kWh)", altura=430)
    fig.update_layout(hovermode="x unified")
    mostrar(fig)
    st.markdown(
        "<span class='note'>Faixas de fundo: "
        + " ".join(f"<span style='background:{COR_BAND[b]};opacity:.75;padding:1px 9px;border-radius:4px;color:white;font-weight:600'>{b}</span>" for b in COR_BAND)
        + " &nbsp;·&nbsp; Tarifa efetiva = Σ valor da fatura ÷ Σ kWh, já embutindo bandeira e eventual adicional por fator de potência.</span>",
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)

    # Gráfico 5 · barras agrupadas: Δ% vs verde
    bb = tm[tm["bandeira"] != "Verde"].groupby(["bandeira", "classe_nome"])["delta_pct"].mean().reset_index()
    fig = go.Figure()
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = bb[bb["classe_nome"] == cl].set_index("bandeira").reindex(["Amarela", "Vermelha 1", "Vermelha 2"])
        fig.add_trace(
            go.Bar(
                x=s.index, y=s["delta_pct"], name=cl, marker_color=COR_CLASSE[cl],
                text=[f"+{num(v, 1)}%" if pd.notna(v) else "" for v in s["delta_pct"]], textposition="outside",
                hovertemplate="%{x}: +%{y:.1f}% sobre a tarifa verde",
            )
        )
    estilo(fig, "5 · Quanto cada bandeira encarece o kWh", x="Bandeira tarifária", y="Aumento sobre a tarifa na bandeira verde (%)", altura=400)
    fig.update_layout(barmode="group")
    with col_a:
        if bb.empty:
            st.info("No período selecionado só há bandeira verde — amplie o período para ver o efeito das bandeiras.")
        else:
            mostrar(fig)

    # Gráfico 6 · % de faturas com FP baixo
    fp = d.groupby("classe_nome").agg(pct=("fp_baixo", "mean"), fpm=("fator_potencia", "mean")).reset_index()
    fp["pct"] *= 100
    fp = fp.set_index("classe_nome").reindex([c for c in CLASSE_NOME.values() if c in classes_sel]).reset_index()
    fig = go.Figure(
        go.Bar(
            x=fp["classe_nome"], y=fp["pct"], marker_color=[COR_CLASSE[c] for c in fp["classe_nome"]],
            text=[f"{num(v, 0)}%" for v in fp["pct"]], textposition="outside",
            customdata=fp["fpm"], hovertemplate="%{x}: %{y:.1f}% das faturas<br>FP médio: %{customdata:.3f}<extra></extra>",
        )
    )
    estilo(fig, f"6 · Faturas com fator de potência abaixo de {num(LIMITE_FP, 2)} (pagam adicional)", x="Classe de consumo",
           y="Faturas com FP < 0,92 (%)", altura=400, legenda=False)
    fig.update_yaxes(range=[0, 110])
    with col_b:
        mostrar(fig)

    # Resposta dinâmica
    itens = []
    cls_sel_nomes = [c for c in CLASSE_NOME.values() if c in classes_sel]
    pos_pre = [TARIFA_BASE[(c, True)] / TARIFA_BASE[(c, False)] - 1 for c in cls_sel_nomes]
    itens.append(
        f"<b>Reajuste de abr/2025:</b> a tarifa (em bandeira verde) subiu <b>≈ {num(np.mean(pos_pre) * 100, 1)}%</b> em todas as classes "
        "— é um degrau único e permanente, visível na linha do gráfico 4."
    )
    if not bb.empty:
        ad = tm[tm["bandeira"] != "Verde"].groupby("bandeira")["adicional"].mean()
        partes = ", ".join(f"{b}: <b>+R$ {num(ad[b], 3)}/kWh</b>" for b in ["Amarela", "Vermelha 1", "Vermelha 2"] if b in ad.index)
        itens.append(f"<b>Bandeiras:</b> o adicional é o mesmo valor em reais para todas as classes ({partes}), mas pesa mais em % onde a tarifa-base é menor.")
        if "Rural" in classes_sel and "Residencial" in classes_sel:
            r = bb[(bb["classe_nome"] == "Rural") & (bb["bandeira"] == "Vermelha 2")]["delta_pct"]
            s_ = bb[(bb["classe_nome"] == "Residencial") & (bb["bandeira"] == "Vermelha 2")]["delta_pct"]
            if len(r) and len(s_):
                itens.append(f"Na bandeira vermelha 2 o kWh rural encarece <b>{num(r.iloc[0], 1)}%</b> contra <b>{num(s_.iloc[0], 1)}%</b> do residencial.")
    if not fp.empty:
        pior = fp.sort_values("pct", ascending=False).iloc[0]
        itens.append(f"<b>Fator de potência:</b> {pior['classe_nome']} é a classe mais exposta ao adicional — <b>{num(pior['pct'], 0)}%</b> das faturas ficam abaixo de 0,92.")
    ordem = tm.groupby("classe_nome")["tarifa"].mean().sort_values(ascending=False)
    if len(ordem) > 1:
        itens.append(f"<b>Ranking:</b> {' > '.join(ordem.index)} (do kWh mais caro ao mais barato).")
    resposta(itens)

# ═════════════════════════════ P3 ═════════════════════════════
with tab3:
    pergunta(
        "A geração solar está crescendo na base de clientes e <b>quanto ela reduz o consumo</b> medido na rede e a fatura?"
    )

    # Adopters: unidades com os dois estados dentro do período filtrado
    est = d.groupby("codigo_unidade")["solar"].agg(["min", "max"])
    adot = est[(est["min"] == False) & (est["max"] == True)].index  # noqa: E712
    da = d[d["codigo_unidade"].isin(adot)]
    por_estado = da.groupby(["codigo_unidade", "classe_nome", "solar"])[["consumo_rel", "valor_rel"]].mean().reset_index()
    pv = por_estado.pivot_table(index=["codigo_unidade", "classe_nome"], columns="solar", values=["consumo_rel", "valor_rel"])
    if len(pv):
        red = pd.DataFrame(
            {
                "consumo": (pv[("consumo_rel", True)] / pv[("consumo_rel", False)] - 1) * 100,
                "fatura": (pv[("valor_rel", True)] / pv[("valor_rel", False)] - 1) * 100,
            }
        ).reset_index()
    else:
        red = pd.DataFrame(columns=["codigo_unidade", "classe_nome", "consumo", "fatura"])

    n_solar_bills = int(d["solar"].sum())
    minimas = int((d["fatura_minima"] & d["solar"]).sum())
    k1, k2, k3, k4 = st.columns(4)
    kpi(k1, "Unidades que adotaram solar", num(len(adot)), "no período (começaram sem e passaram a ter geração)")
    kpi(k2, "Redução mediana do consumo", f"{num(-red['consumo'].median(), 0)}%" if len(red) else "–", "energia retirada da rede, mesma unidade antes × depois")
    kpi(k3, "Redução mediana da fatura", f"{num(-red['fatura'].median(), 0)}%" if len(red) else "–", "descontados sazonalidade e reajuste")
    kpi(k4, "Faturas no piso de R$ 30", num(minimas), f"entre {num(n_solar_bills)} faturas de unidades com solar")
    st.write("")

    col_a, col_b = st.columns(2)

    # Gráfico 7 · adoção ao longo do tempo
    ad_t = d[d["solar"]].groupby(["mes_referencia", "classe_nome"])["codigo_unidade"].nunique().reset_index(name="n")
    fig = go.Figure()
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = ad_t[ad_t["classe_nome"] == cl]
        if s.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=s["mes_referencia"], y=s["n"], name=cl, mode="lines+markers", stackgroup="s",
                line=dict(color=COR_CLASSE[cl], width=2), marker=dict(size=5),
                hovertemplate="%{y} unidades",
            )
        )
    estilo(fig, "7 · Unidades com geração solar ao longo do tempo", x="Mês de referência", y="Unidades com solar (acumulado empilhado)", altura=420)
    fig.update_layout(hovermode="x unified")
    with col_a:
        if ad_t.empty:
            st.info("Nenhuma unidade com geração solar nos filtros atuais.")
        else:
            mostrar(fig)
            st.caption("Só residencial e comercial têm geração solar; industrial e rural não registram.")

    # Gráfico 8 · histograma da redução
    fig = go.Figure()
    for cl in [c for c in CLASSE_NOME.values() if c in classes_sel]:
        s = red[red["classe_nome"] == cl]
        if s.empty:
            continue
        fig.add_trace(
            go.Histogram(
                x=s["consumo"], name=cl, marker_color=COR_CLASSE[cl], opacity=0.85, xbins=dict(size=2.5),
                hovertemplate="Redução de %{x:.0f}%: %{y} unidades",
            )
        )
    if len(red):
        med = red["consumo"].median()
        fig.add_vline(x=med, line_dash="dash", line_color=COR_TEXTO)
        fig.add_annotation(x=med, yref="paper", y=1.0, text=f"Mediana: {num(med, 0)}%", showarrow=False,
                           xanchor="left", yanchor="top", font=dict(size=11), bgcolor="rgba(255,255,255,.85)")
    estilo(fig, "8 · Redução do consumo da rede, por unidade que adotou solar", x="Variação do consumo após a instalação (%)", y="Número de unidades", altura=420)
    fig.update_layout(barmode="stack", bargap=0.04)
    with col_b:
        if red.empty:
            st.info("Sem unidades que tenham migrado para solar dentro do período filtrado. Amplie o período.")
        else:
            mostrar(fig)
            st.caption("Comparação pareada: cada unidade contra ela mesma, relativa à média da classe no mesmo mês.")

    itens = []
    if ad_t.empty:
        itens.append("Nenhuma unidade com solar nos filtros atuais.")
    else:
        prim, ult = d["mes_referencia"].min(), d["mes_referencia"].max()
        n0 = d[(d["mes_referencia"] == prim) & d["solar"]]["codigo_unidade"].nunique()
        n1 = d[(d["mes_referencia"] == ult) & d["solar"]]["codigo_unidade"].nunique()
        itens.append(f"<b>Adoção crescente:</b> de <b>{num(n0)}</b> unidades com solar em {mes_label(prim)} para <b>{num(n1)}</b> em {mes_label(ult)}, sem sinal de saturação.")
    if len(red):
        itens.append(
            f"<b>Impacto no consumo:</b> a energia retirada da rede cai em mediana <b>{num(-red['consumo'].median(), 0)}%</b> "
            f"(faixa típica {num(-red['consumo'].quantile(.75), 0)}% a {num(-red['consumo'].quantile(.25), 0)}%) — efeito estável entre unidades."
        )
        itens.append(f"<b>Impacto na fatura:</b> queda mediana de <b>{num(-red['fatura'].median(), 0)}%</b>, em linha com a do consumo: a fatura acompanha a energia retirada da rede.")
    if minimas:
        itens.append(f"<b>Efeito colateral:</b> {num(minimas)} faturas chegaram ao piso de R$ 30 — o cliente solar praticamente zera a conta variável.")
    resposta(itens)

# ═════════════════════════════ Estatísticas ═════════════════════════════
with tab4:
    st.markdown("#### Estatísticas agregadas por categoria")
    agrup = st.radio("Agrupar por", ["Classe", "Regional", "Bandeira tarifária", "Geração solar"], horizontal=True)
    chave = {"Classe": "classe_nome", "Regional": "regional", "Bandeira tarifária": "bandeira_nome", "Geração solar": "geracao_solar"}[agrup]

    def agg(g):
        ok = g[~g["fatura_minima"]]
        return pd.Series(
            {
                "Faturas": len(g),
                "Unidades": g["codigo_unidade"].nunique(),
                "Consumo médio (kWh)": g["consumo_kwh"].mean(),
                "Consumo mediano (kWh)": g["consumo_kwh"].median(),
                "Demanda média (kW)": g["demanda_kw"].mean(),
                "Consumo na ponta (%)": g["ponta_pct"].mean(),
                "Fator de potência médio": g["fator_potencia"].mean(),
                "Fatura média (R$)": g["valor_fatura_reais"].mean(),
                "Tarifa efetiva (R$/kWh)": ok["valor_fatura_reais"].sum() / ok["consumo_kwh"].sum() if len(ok) else np.nan,
                "Área média (m²)": g["area_construida_m2"].mean(),
                "Equipamentos (média)": g["num_equipamentos"].mean(),
            }
        )

    tabela = d.groupby(chave).apply(agg, include_groups=False).reset_index().rename(columns={chave: agrup})
    st.dataframe(
        tabela,
        width="stretch",
        hide_index=True,
        column_config={
            "Faturas": st.column_config.NumberColumn(format="%d"),
            "Unidades": st.column_config.NumberColumn(format="%d"),
            "Consumo médio (kWh)": st.column_config.NumberColumn(format="%.0f"),
            "Consumo mediano (kWh)": st.column_config.NumberColumn(format="%.0f"),
            "Demanda média (kW)": st.column_config.NumberColumn(format="%.1f"),
            "Consumo na ponta (%)": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=20),
            "Fator de potência médio": st.column_config.NumberColumn(format="%.3f"),
            "Fatura média (R$)": st.column_config.NumberColumn(format="R$ %.0f"),
            "Tarifa efetiva (R$/kWh)": st.column_config.NumberColumn(format="R$ %.3f"),
            "Área média (m²)": st.column_config.NumberColumn(format="%.0f"),
            "Equipamentos (média)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    st.download_button(
        "⬇️ Baixar faturas filtradas (CSV)",
        d[[c for c in df_all.columns[:16]]].to_csv(index=False).encode("utf-8"),
        "consumo_energia_filtrado.csv",
        "text/csv",
    )

    st.markdown("---")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Pré-processamento")
        st.markdown(
            f"""
Os dados já chegaram **limpos** (48.000 faturas, sem valores ausentes, sem ids duplicados, 2.000 unidades × 24 meses completos).
Foram feitas apenas transformações analíticas:

1. **Datas:** `mes_referencia` convertida para data; derivado `mes_num` (1–12) para a sazonalidade.
2. **Rótulos:** classe e bandeira com nomes legíveis; `geracao_solar` (sim/nao) → indicador lógico.
3. **Índice de consumo** (gráficos 2 e 3): `consumo_kwh ÷ média da própria unidade × 100`, calculado separadamente
   para meses com e sem solar, para isolar a sazonalidade do porte da unidade e da queda causada pelo solar.
4. **Tarifa efetiva** (gráficos 4 e 5): `Σ valor_fatura ÷ Σ consumo_kwh`. Faturas no **piso de R$ 30** (365 das 368 são de unidades
   solares) ficam fora, pois não refletem a tarifa por kWh.
5. **Variação por bandeira:** diferença da tarifa do mês contra a tarifa em bandeira verde da mesma classe, antes e depois do reajuste.
6. **Efeito solar** (gráfico 8): para cada unidade que passou a gerar energia, compara-se o consumo (e a fatura) relativo à
   média da classe no mesmo mês, antes × depois — o que desconta sazonalidade e reajuste.
7. **Ponta (%)** = `consumo_ponta_kwh ÷ consumo_kwh`; **FP baixo** = `fator_potencia < {LIMITE_FP}` (limite que gera adicional).
"""
        )
    with right:
        st.markdown("#### Ficha do conjunto de dados")
        st.markdown(
            """
- **Arquivo:** `consumo_energia.csv` · 48.000 linhas × 16 colunas · jan/2024 – dez/2025
- **Unidade de análise:** uma fatura por unidade consumidora por mês
- **Colunas usadas nos gráficos:** `mes_referencia`, `classe`, `consumo_kwh`, `temperatura_media_mes`, `bandeira_tarifaria`,
  `valor_fatura_reais`, `fator_potencia`, `geracao_solar`, `codigo_unidade`
- **Colunas usadas em filtros, tabela e indicadores:** `regional`, `consumo_ponta_kwh`, `demanda_kw`, `area_construida_m2`, `num_equipamentos`
- **Regras do dataset:** tarifa reajustada em abr/2025; bandeira acrescenta valor por kWh; FP < 0,92 paga adicional;
  geração solar compensa parte do consumo.
- **Cores:** a mesma cor representa a mesma classe em todos os gráficos
  (<span style='color:#2563EB'>■</span> Residencial, <span style='color:#F97316'>■</span> Comercial,
  <span style='color:#7C3AED'>■</span> Industrial, <span style='color:#0D9488'>■</span> Rural).
""",
            unsafe_allow_html=True,
        )

st.markdown(
    "<p class='note' style='text-align:center;margin-top:2rem'>Grupo 9 · Projeto 2 · Programação e Visualização de Dados · Streamlit + Plotly</p>",
    unsafe_allow_html=True,
)
