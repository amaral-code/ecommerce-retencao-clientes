"""
Gera a base de pedidos (fictícia) da Loja Aurora, um e-commerce de casa e decoração.

Os dados são sintéticos, mas foram desenhados com comportamentos realistas:
- aquisição de clientes crescendo ao longo do tempo, com pico na Black Friday;
- retenção que cai rápido nos primeiros meses e depois se estabiliza;
- canais de aquisição com qualidades diferentes (Indicação retém mais, Mídia Paga retém menos);
- clientes adquiridos com cupom de Black Friday voltando menos.

Saída: data/raw/clientes.csv e data/raw/pedidos.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

INICIO = pd.Timestamp("2023-01-01")
FIM = pd.Timestamp("2025-12-31")
meses = pd.period_range(INICIO, FIM, freq="M")

CANAIS = {
    # canal: (peso na aquisição, multiplicador de retenção, ticket médio)
    "Busca Orgânica": (0.28, 1.00, 210),
    "Mídia Paga": (0.30, 0.70, 185),
    "Redes Sociais": (0.20, 0.80, 170),
    "E-mail": (0.10, 1.15, 230),
    "Indicação": (0.12, 1.45, 240),
}
CATEGORIAS = {
    "Decoração": (0.30, 160),
    "Cama, Mesa e Banho": (0.25, 190),
    "Cozinha": (0.20, 150),
    "Móveis": (0.10, 780),
    "Iluminação": (0.15, 220),
}
ESTADOS = ["SP", "RJ", "MG", "RS", "PR", "SC", "BA", "PE", "GO", "DF", "CE", "ES"]
PESOS_ESTADOS = np.array([30, 12, 11, 7, 7, 5, 6, 4, 4, 4, 3, 3], dtype=float)
PESOS_ESTADOS /= PESOS_ESTADOS.sum()

# ---------- 1. Clientes (data da primeira compra) ----------
clientes = []
cid = 1
for i, mes in enumerate(meses):
    novos = int(220 * (1.025 ** i))  # crescimento de ~2,5% ao mês
    if mes.month == 11:  # Black Friday
        novos = int(novos * 2.3)
    if mes.month == 12:
        novos = int(novos * 1.4)
    canais = rng.choice(list(CANAIS), size=novos, p=[v[0] for v in CANAIS.values()])
    dias = rng.integers(0, mes.days_in_month, size=novos)
    for canal, d in zip(canais, dias):
        clientes.append(
            {
                "cliente_id": f"C{cid:06d}",
                "data_primeira_compra": mes.start_time + pd.Timedelta(days=int(d)),
                "canal_aquisicao": canal,
                "estado": rng.choice(ESTADOS, p=PESOS_ESTADOS),
                "adquirido_black_friday": mes.month == 11,
            }
        )
        cid += 1
clientes = pd.DataFrame(clientes)

# ---------- 2. Pedidos ----------
nomes_cat = list(CATEGORIAS)
pesos_cat = [v[0] for v in CATEGORIAS.values()]
pedidos = []
pid = 1
for c in clientes.itertuples(index=False):
    _, mult_ret, ticket_canal = CANAIS[c.canal_aquisicao]
    if c.adquirido_black_friday:
        mult_ret *= 0.6
    # cada cliente tem uma "propensão" individual a recomprar
    propensao = rng.beta(2, 5) * mult_ret
    data = c.data_primeira_compra
    n = 0
    while data <= FIM:
        cat = rng.choice(nomes_cat, p=pesos_cat)
        ticket_cat = CATEGORIAS[cat][1]
        valor = rng.lognormal(np.log((ticket_canal + ticket_cat) / 2), 0.45)
        desconto = 0.0
        if data.month == 11 and 20 <= data.day <= 30:
            desconto = round(valor * rng.uniform(0.15, 0.35), 2)
        pedidos.append(
            {
                "pedido_id": f"P{pid:07d}",
                "cliente_id": c.cliente_id,
                "data_pedido": data.normalize(),
                "categoria": cat,
                "valor_bruto": round(valor, 2),
                "desconto": desconto,
                "valor_liquido": round(valor - desconto, 2),
                "numero_compra": n + 1,
            }
        )
        pid += 1
        n += 1
        # probabilidade de voltar cai a cada compra "perdida" e sobe com o hábito
        p_volta = min(0.92, propensao * (1 + 0.15 * min(n, 4)))
        if rng.random() > p_volta:
            break
        data = data + pd.Timedelta(days=int(rng.gamma(2.0, 45)) + 7)

pedidos = pd.DataFrame(pedidos)
pedidos = pedidos[pedidos["data_pedido"] <= FIM]

clientes.to_csv(RAW / "clientes.csv", index=False, date_format="%Y-%m-%d")
pedidos.to_csv(RAW / "pedidos.csv", index=False, date_format="%Y-%m-%d")
print(f"Clientes: {len(clientes):,} | Pedidos: {len(pedidos):,}")
