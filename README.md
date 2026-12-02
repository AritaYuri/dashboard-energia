# Dashboard · Consumo de energia (Grupo 9 · Projeto 2)

Streamlit + Plotly. Dados: `data/consumo_energia.csv` (48.000 faturas, jan/2024–dez/2025).

## Rodar localmente
```
pip install -r requirements.txt
streamlit run app.py
```

## Publicar (Streamlit Community Cloud)
1. Suba esta pasta para um repositório público no GitHub (com `data/` e `requirements.txt`).
2. Em share.streamlit.io: *New app* → escolha o repositório → *Main file path*: `app.py` → Deploy.

## Perguntas de pesquisa
1. Como o consumo varia ao longo do ano em cada classe e quanto a temperatura explica essa sazonalidade? (gráficos 1, 2, 3)
2. Quanto custa o kWh em cada classe e como o reajuste de abr/2025 e as bandeiras o alteram? (gráficos 4, 5, 6)
3. A geração solar está crescendo e quanto reduz o consumo medido na rede? (gráficos 7, 8)
