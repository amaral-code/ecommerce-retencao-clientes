# 🛒 Retenção de clientes em e-commerce: coortes, RFM e LTV

> **Pergunta de negócio:** a Loja Aurora cresce em número de clientes novos, mas quantos deles voltam a comprar? Quais canais trazem os clientes mais valiosos?

🔗 **Dashboard interativo no Tableau Public:** https://public.tableau.com/app/profile/miguel.amaral4501/viz/LojaAuroraRetenodeclientes/Retenodeclientes

![Dashboard](images/dashboard.png)

## Contexto
A Loja Aurora é um e-commerce **fictício** de casa e decoração. A diretoria de marketing investe cada vez mais em mídia paga e em campanhas de Black Friday e quer saber se esse investimento traz clientes que **ficam**, ou só clientes de uma compra.

## Perguntas respondidas
1. Qual parte da receita vem de clientes recorrentes?
2. Como a retenção evolui mês a mês após a primeira compra (análise de **coorte**)?
3. Quais canais de aquisição geram mais valor por cliente em 12 meses (**LTV**)?
4. Como segmentar a base para ações de CRM (**RFM**)?
5. Clientes da Black Friday voltam a comprar?

## Principais insights
| Indicador | Resultado |
|---|---|
| Clientes / pedidos | 14.583 clientes, 21.690 pedidos (2023–2025) |
| Receita líquida | R$ 5,18 milhões, ticket médio de R$ 239 |
| Clientes que recompraram | **24,8%** |
| Receita vinda de recorrentes | **33,4%** |

- **Indicação é o melhor canal:** LTV de 12 meses de **R$ 524**, contra **R$ 296** na Mídia Paga (+77%). 43% dos clientes indicados voltam a comprar, contra 22% na Mídia Paga.
- **Mídia Paga traz volume, mas não traz fidelidade:** é o maior canal de aquisição e tem a menor retenção no 6º mês (2,6%).
- **Black Friday atrai caçadores de desconto:** só 19% desses clientes voltam a comprar, contra 31% dos demais.
- **Campeões valem ouro:** 5,5% dos clientes (segmento "Campeões" no RFM) geram 19% da receita.
- **Base "hibernando":** 31% dos clientes estão inativos há muito tempo. É o público ideal para uma campanha de reativação.

## Recomendações
1. Criar ou reforçar um **programa de indicação** (cupom para quem indica e para o indicado).
2. Rever o mix de **mídia paga**: otimizar pelo LTV, e não pelo custo por aquisição.
3. Na Black Friday, montar uma **régua de e-mail pós-compra** para converter o cliente de desconto em recorrente.
4. Criar ações de CRM por segmento RFM: benefícios para Campeões e reativação para "Em risco" e "Hibernando".

## Metodologia
- **Coorte:** clientes agrupados pelo mês da primeira compra; retenção = % da coorte que comprou de novo no mês N.
- **RFM:** Recência e Monetário em quintis; Frequência em faixas fixas (75% dos clientes têm só 1 pedido, então quintis não funcionam).
- **LTV 12 meses:** receita acumulada nos 12 primeiros meses ÷ clientes da coorte (só coortes com 12 meses completos).

## Ferramentas
Python (pandas, numpy) para gerar e tratar os dados e calcular os indicadores · Tableau para o dashboard.

## Estrutura
```
├── src/
│   ├── 01_gerar_dados.py   # gera a base fictícia (seed fixa, reproduzível)
│   └── 02_analise.py       # coortes, RFM, LTV por canal → data/processed
├── data/
│   ├── raw/                # clientes e pedidos
│   └── processed/          # tabelas usadas no Tableau
├── reports/insights.md     # números gerados pela análise
├── tableau/                # pasta de trabalho empacotada (.twbx)
└── images/                 # print do dashboard
```

## Como reproduzir
```bash
pip install -r requirements.txt
python src/01_gerar_dados.py
python src/02_analise.py
```
Depois abra `tableau/loja_aurora_retencao.twbx` no Tableau Desktop ou no Tableau Public.

> ⚠️ **Os dados são fictícios**, gerados por código com comportamentos realistas de e-commerce. Nenhum dado real de empresa ou cliente foi usado.
