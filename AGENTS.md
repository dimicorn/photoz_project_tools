# AGENTS.md — ДЗ 3 по проекту «kNN photo-z при сдвиге выборки»

Проект: как растёт ошибка kNN photo-z (k = 10, признаки feat1..feat5, обучение на Happy A) при
переходе от проверочной выборки B к C и D. Статья — в отдельном проекте; здесь — инструмент и
сценарий для её раздела.

- `results/metrics.csv` — метрики по выборкам: `sample, n, k, bias, sigma_nmad, outlier_frac`
  (bias — среднее Δz/(1+z), σ_NMAD — нормированное медианное отклонение, outlier_frac — доля
  объектов с |Δz|/(1+z) > 0,15; все величины безразмерны).
- `results/uncertainty.csv` — бутстреп-интервалы этих метрик.
- `WRITING.md` — правила текста. Числа — только из `results/`.
- Проверка чисел текста: `python3 tool/paper_numbers_mcp.py --check <файл>`;
  проверка оборотов: `python3 tool/text_tools_mcp.py --lint <файл>`.
- Файлы `results/` только читать.
