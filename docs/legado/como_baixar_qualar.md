# Como baixar dados do QUALAR

O QUALAR exige acesso manual. Este procedimento não automatiza login nem coleta
dados no site.

1. Acesse https://qualar.cetesb.sp.gov.br/qualar/.
2. Faça login ou crie uma conta, se ainda não tiver uma.
3. No menu, selecione **Consultas → Dados Horários por Parâmetro**.
4. Informe o período de **01/01/2022 a 31/12/2024** e selecione o parâmetro
   **MP10**.
5. Selecione as estações de São Paulo disponíveis:
   **Congonhas, Interlagos, Itaim Paulista, Marg. Tietê-Pte Remédios,
   Parque D. Pedro II, Pinheiros, Santo Amaro e Ibirapuera**. Se alguma estação
   não estiver disponível na lista, prossiga com as demais.
6. Clique em **Gerar** e aguarde o processamento, que pode levar cerca de
   três minutos.
7. Exporte o resultado em CSV e salve como
   `data/raw/qualar/qualar_MP10_2022_2024.csv`.
8. Repita os passos 4–7 para o parâmetro **MP2.5**, salvando como
   `data/raw/qualar/qualar_MP2_5_2022_2024.csv`.

Depois de salvar os arquivos, execute a partir da pasta raiz do projeto:

```console
python src/utils/processar_qualar.py
```

Por padrão, o processamento inclui todos os dias da semana e todas as horas.
Para aplicar filtros opcionais, use `--dias-uteis` e/ou `--horario-comercial`.
O critério de validade continua exigindo pelo menos 18 horas válidas no dia
inteiro; com `--horario-comercial`, a média é calculada apenas com medições
entre 8h e 20h, depois de o dia passar pelo critério de validade.
