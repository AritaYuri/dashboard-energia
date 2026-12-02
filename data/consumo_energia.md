# Consumo de energia de unidades consumidoras

Faturamento mensal de 2.000 unidades consumidoras de uma distribuidora de energia
elétrica. Cada linha é a fatura de uma unidade num mês.

- **Linhas:** 48.000
- **Colunas:** 16
- **Período:** janeiro de 2024 a dezembro de 2025
- **Granularidade:** uma fatura por unidade por mês
- **Arquivo:** `consumo_energia.csv`, separado por vírgula, codificação UTF-8

O consumo registrado é a energia retirada da rede. Unidades com geração solar compensam
parte do consumo com a energia que injetam. A tarifa de cada classe foi reajustada em
abril de 2025. A bandeira tarifária do mês acrescenta um valor por kWh à fatura. Unidades
com fator de potência abaixo de 0,92 pagam um adicional.

## Colunas

| coluna | descrição | unidade |
|---|---|---|
| `id_medicao` | identificador da fatura | |
| `mes_referencia` | primeiro dia do mês faturado | AAAA-MM-DD |
| `codigo_unidade` | código da unidade consumidora | |
| `classe` | classe de consumo: residencial, comercial, industrial ou rural | |
| `regional` | regional da distribuidora que atende a unidade | |
| `bandeira_tarifaria` | bandeira do mês: verde, amarela, vermelha_1 ou vermelha_2 | |
| `geracao_solar` | se a unidade tinha geração solar no mês (sim ou nao) | |
| `consumo_kwh` | energia consumida da rede no mês | kWh |
| `consumo_ponta_kwh` | parte do consumo no horário de ponta (18h às 21h) | kWh |
| `demanda_kw` | demanda média de potência | kW |
| `fator_potencia` | fator de potência médio | |
| `valor_fatura_reais` | valor total da fatura | R$ |
| `dias_faturados` | dias do ciclo de faturamento | dias |
| `area_construida_m2` | área construída da unidade | m² |
| `num_equipamentos` | número de equipamentos elétricos declarados | |
| `temperatura_media_mes` | temperatura média do mês na regional | °C |
