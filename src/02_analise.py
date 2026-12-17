"""
Análise de retenção da Loja Aurora: coortes, RFM e LTV por canal.

Entrada: data/raw/clientes.csv, data/raw/pedidos.csv
Saída (usada pelo Tableau): data/processed/*.csv e reports/insights.md
"""
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
OUT = BASE / "data" / "processed"
REP = BASE / "reports"
OUT.mkdir(parents=True, exist_ok=True)
REP.mkdir(parents=True, exist_ok=True)

clientes = pd.read_csv(RAW / "clientes.csv", parse_dates=["data_primeira_compra"])
pedidos = pd.read_csv(RAW / "pedidos.csv", parse_dates=["data_pedido"])
DATA_REF = pedidos["data_pedido"].max() + pd.Timedelta(days=1)

# ---------- 1. Base enriquecida ----------
df = pedidos.merge(clientes, on="cliente_id", how="left")
df["coorte"] = df["data_primeira_compra"].dt.to_period("M")
df["mes_pedido"] = df["data_pedido"].dt.to_period("M")
df["mes_relativo"] = (df["mes_pedido"] - df["coorte"]).apply(lambda x: x.n)
df["tipo_cliente"] = np.where(df["numero_compra"] == 1, "Novo", "Recorrente")

enriquecida = df.copy()
enriquecida["coorte"] = enriquecida["coorte"].dt.to_timestamp()
enriquecida["mes_pedido"] = enriquecida["mes_pedido"].dt.to_timestamp()
enriquecida.to_csv(OUT / "pedidos_enriquecidos.csv", index=False, date_format="%Y-%m-%d")

# ---------- 2. Tabela de coortes ----------
ativos = df.groupby(["coorte", "mes_relativo"])["cliente_id"].nunique().rename("clientes_ativos")
tamanho = df[df["mes_relativo"] == 0].groupby("coorte")["cliente_id"].nunique().rename("tamanho_coorte")
coortes = ativos.reset_index().merge(tamanho.reset_index(), on="coorte")
coortes["retencao"] = coortes["clientes_ativos"] / coortes["tamanho_coorte"]
coortes = coortes[coortes["mes_relativo"].between(1, 12)]  # mês 0 é sempre 100%
coortes["coorte"] = coortes["coorte"].dt.to_timestamp()
coortes["coorte_label"] = coortes["coorte"].dt.strftime("%Y-%m")
coortes["pct_label"] = coortes["retencao"].map(lambda v: f"{v:.0%}")
coortes.to_csv(OUT / "coortes_retencao.csv", index=False, date_format="%Y-%m-%d")

# ---------- 3. RFM ----------
rfm = df.groupby("cliente_id").agg(
    ultima_compra=("data_pedido", "max"),
    frequencia=("pedido_id", "count"),
    valor_monetario=("valor_liquido", "sum"),
)
rfm["recencia_dias"] = (DATA_REF - rfm["ultima_compra"]).dt.days
rfm["R"] = pd.qcut(rfm["recencia_dias"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
# 75% dos clientes têm só 1 pedido, então quintis não funcionam para F: usamos faixas fixas
rfm["F"] = pd.cut(rfm["frequencia"], [0, 1, 2, 3, np.inf], labels=[1, 3, 4, 5]).astype(int)
rfm["M"] = pd.qcut(rfm["valor_monetario"], 5, labels=[1, 2, 3, 4, 5]).astype(int)


def segmento(r, f):
    if r >= 4 and f >= 4:
        return "Campeões"
    if r >= 3 and f >= 3:
        return "Leais"
    if r >= 4 and f <= 2:
        return "Novos promissores"
    if r == 3 and f <= 2:
        return "Precisam de atenção"
    if r <= 2 and f >= 3:
        return "Em risco"
    return "Hibernando"


rfm["segmento"] = [segmento(r, f) for r, f in zip(rfm["R"], rfm["F"])]
rfm = rfm.reset_index().merge(clientes[["cliente_id", "canal_aquisicao", "estado"]], on="cliente_id")
rfm["valor_monetario"] = rfm["valor_monetario"].round(2)
rfm.to_csv(OUT / "rfm_clientes.csv", index=False, date_format="%Y-%m-%d")

# ---------- 4. Resumo por canal (só coortes com 12 meses de histórico) ----------
madura = df[df["coorte"] <= pd.Period("2024-12", "M")]
base_canal = madura.groupby("canal_aquisicao")["cliente_id"].nunique()


def retencao_mes(m):
    return (
        madura[madura["mes_relativo"] == m].groupby("canal_aquisicao")["cliente_id"].nunique()
        / base_canal
    )


ltv12 = (
    madura[madura["mes_relativo"] <= 12].groupby("canal_aquisicao")["valor_liquido"].sum() / base_canal
)
resumo = pd.DataFrame(
    {
        "clientes": base_canal,
        "retencao_m1": retencao_mes(1),
        "retencao_m3": retencao_mes(3),
        "retencao_m6": retencao_mes(6),
        "ltv_12m": ltv12.round(2),
        "pct_recompra": madura.groupby("cliente_id")
        .agg(canal=("canal_aquisicao", "first"), n=("pedido_id", "count"))
        .assign(rec=lambda x: x["n"] > 1)
        .groupby("canal")["rec"]
        .mean(),
    }
)
resumo.index.name = "canal_aquisicao"
resumo = resumo.reset_index()
resumo.to_csv(OUT / "resumo_canais.csv", index=False)

# ---------- 5. Insights ----------
total_clientes = clientes["cliente_id"].nunique()
receita = df["valor_liquido"].sum()
pct_rec = (df.groupby("cliente_id")["pedido_id"].count() > 1).mean()
ret_m1 = coortes[coortes["mes_relativo"] == 1]["retencao"].mean()
ret_m6 = coortes[coortes["mes_relativo"] == 6]["retencao"].mean()
bf = madura.groupby(["cliente_id"]).agg(bf=("adquirido_black_friday", "first"), n=("pedido_id", "count"))
rec_bf = (bf[bf["bf"]]["n"] > 1).mean()
rec_nbf = (bf[~bf["bf"]]["n"] > 1).mean()
seg = rfm.groupby("segmento").agg(clientes=("cliente_id", "count"), receita=("valor_monetario", "sum"))
seg["pct_clientes"] = seg["clientes"] / seg["clientes"].sum()
seg["pct_receita"] = seg["receita"] / seg["receita"].sum()
receita_recorrente = df[df["tipo_cliente"] == "Recorrente"]["valor_liquido"].sum() / receita

linhas = [
    "# Insights — Loja Aurora (dados fictícios)",
    "",
    f"- Clientes: {total_clientes:,} | Pedidos: {len(df):,} | Receita líquida: R$ {receita:,.0f}",
    f"- Ticket médio: R$ {df['valor_liquido'].mean():,.2f}",
    f"- {pct_rec:.1%} dos clientes compraram mais de uma vez",
    f"- Clientes recorrentes geram {receita_recorrente:.1%} da receita",
    f"- Retenção média no mês 1: {ret_m1:.1%} | no mês 6: {ret_m6:.1%}",
    f"- Taxa de recompra — clientes da Black Friday: {rec_bf:.1%} vs demais: {rec_nbf:.1%}",
    "",
    "## Por canal (coortes 2023–2024)",
    "```\n" + resumo.round(3).to_string(index=False) + "\n```",
    "",
    "## Segmentos RFM",
    "```\n" + seg.sort_values("receita", ascending=False).round(3).to_string() + "\n```",
]
(REP / "insights.md").write_text("\n".join(linhas), encoding="utf-8")
print("\n".join(linhas))
