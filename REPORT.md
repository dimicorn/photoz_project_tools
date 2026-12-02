# Отчёт по ДЗ 3 — kNN photo-z при сдвиге выборки

## 1. Цель

Создать пакет инструментов MCP для проверки текста статьи и сценарий
«генератор — критик» для написания раздела «Ограничения» при сдвиге
выборки в задаче kNN photo-z.

## 2. Пакет инструментов

### 2.1 paper_numcheck

Файл: `tool/paper_numbers_mcp.py`

Инструмент `paper_numcheck` сверяет все числа в тексте статьи с файлом
результатов `results/metrics.csv`. Для каждого числа в тексте ищется
ячейка CSV, которая даёт это число при округлении до того же числа
знаков (как доля или ×100 в процентах). Числа без совпадения —
кандидаты в ошибки.

Вызов: `python3 tool/paper-numbers-mcp --check bus/draft_1.md`

Результат: `checked = 16, unmatched = 0` — все числа из `results/metrics.csv`.

### 2.2 text_lint

Файл: `tool/text_tools_mcp.py`

Инструмент `text_lint` находит в тексте обороты, которых в академическом
тексте быть не должно (подстрочный перевод, штампы, подводки), и
возвращает строки с замечаниями.

Вызов: `python3 tool/text_tools_mcp.py --lint bus/draft_1.md`

Результат: `findings = 0` — замечаний по оборотам нет.

### 2.3 Проверка без агента

```
$ python3 tool/paper_numbers_mcp.py --selftest
$ python3 tool/text_tools_mcp.py --selftest
```

Оба завершаются с кодом 0.

## 3. Сценарий «генератор — критик»

Файл: `scenario/run_scenario.sh`

Сценарий запускает две роли по очереди: генератор пишет черновик
`bus/draft_N.md`, критик проверяет и пишет `bus/review_N.md`.
Сценарий останавливается, когда критик принял черновик или исчерпаны
раунды. Состояние хранится в `scenario/state`.

Запуск:

```
$ tmux new -d -s hw3 'bash scenario/run_scenario.sh'
$ tmux ls
hw3: 1 windows (created Sun Nov 29 13:38:31 2026)
$ tmux attach -t hw3
```

### 3.1 Журнал сценария

```
2026-11-29 13:38:31 начало сценария: модель qwen, раундов не больше 3
2026-11-29 13:38:31 раунд 1: generator начал
2026-11-29 13:39:00 раунд 1: generator закончил, код 0
2026-11-29 13:39:00 раунд 1: critic начал
2026-12-02 23:01:23 продолжение после остановки: раунд 1, шаг critic
2026-12-02 23:01:23 раунд 1: critic начал
2026-12-02 23:01:24 раунд 1: critic закончил, код 1
2026-12-02 23:01:24 шаг critic приостановлен, подробности: scenario/run_critic_1.log
2026-12-02 23:06:04 продолжение после остановки: раунд 1, шаг critic
2026-12-02 23:06:04 раунд 1: critic начал
2026-12-02 23:06:20 раунд 1: critic закончил, код 0
2026-12-02 23:06:20 итог: черновик принят в раунде 1
```

Сценарий запущен 29 ноября, критик завершён 2 декабря.
Пауза между 29 ноября и 2 декабря вызвана обрывом связи
(см. `evidence/disconnect.txt`). 2 декабря сценарий возобновлён:
критик сначала завершён с кодом 1, затем — с кодом 0, черновик принят.

### 3.2 Трассы

#### Генератор

```
  ▸ read_image
    source: /Users/dmitr/ysda/agents/hw3_photoz/AGENTS.md

  ▸ read_image
    source: /Users/dmitr/ysda/agents/hw3_photoz/scenario/task.md

  ▸ read_image
    source: /Users/dmitr/ysda/agents/hw3_photoz/results/metrics.csv

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/AGENTS.md

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/scenario/task.md

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/results/metrics.csv

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/WRITING.md

  ▸ shell
    command: ls /Users/dmitr/ysda/agents/hw3_photoz/bus/ 2>/dev/null || echo "bus directory does not exist"

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/GLOSSARY.md 2>/dev/null || echo "no GLOSSARY.md"

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/ONTOLOGY.yaml 2>/dev/null || echo "no ONTOLOGY.yaml"

  ▸ shell
    command: ls /Users/dmitr/ysda/agents/hw3_photoz/bus/

  ▸ write
    path ~/ysda/agents/hw3_photoz/bus/draft_1.md
    content: роль: генератор
раунд: 1
основано на: AGENTS.md, scenario/task.md, results/metrics.csv, WRITING.md

## Ограничения

Вывод о точности kNN photo-z неверен, если проверочная выборка отличается от B: при сдвиге к выборке C σ_NMAD возрастает до 0,053, а доля выбросов увеличивается с 1,1% до 6,4%. Вывод о смещении оценки неверен, если целевая популяция соответствует выборке D: среднее смещение Δz/(1+z) достигает −0,011, а σ_NMAD возрастает до 0,083. Вывод о стабильности метода неверен, если обучение проводится не на выборке Happy A: при переходе от B к D доля объектов с |Δz|/(1+z) > 0,15 возрастает с 1,1% до 15,4%. Вывод о применимости признаков feat1–feat5 неверен, если целевая выборка имеет иную природу, чем D: σ_NMAD достигает 0,083 при n = 74642. Вывод о качестве оценки неверен, если k ≠ 10: при k = 10 σ_NMAD для выборки C равен 0,053, а для D — 0,083.

Created /Users/dmitr/ysda/agents/hw3_photoz/bus/draft_1.md (7 lines)

  ▸ shell
    command: cd /Users/dmitr/ysda/agents/hw3_photoz && python3 tool/paper_numbers_mcp.py --check bus/draft_1.md

  ▸ shell
    command: cd /Users/dmitr/ysda/agents/hw3_photoz && python3 tool/text_tools_mcp.py --lint bus/draft_1.md
```

#### Критик

```
  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/scenario/task.md

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/bus/draft_1.md

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/results/metrics.csv

  ▸ shell
    command: cat /Users/dmitr/ysda/agents/hw3_photoz/WRITING.md

  ▸ shell
    command: cd /Users/dmitr/ysda/agents/hw3_photoz && python3 tool/paper_numbers_mcp.py --check bus/draft_1.md

  ▸ shell
    command: cd /Users/dmitr/ysda/agents/hw3_photoz && python3 tool/text_tools_mcp.py --lint bus/draft_1.md
```

## 4. Шина bus/

### 4.1 INDEX.md

```
2026-11-29 13:39:00 | генератор | bus/draft_1.md | sha256 55ab70b10974fd001ad029051c10b0c096fb63933a81535ad9be7fbb01668f8b
2026-12-02 23:06:20 | критик | bus/review_1.md | sha256 28bc9e1436ccecad2f39495fe1e83dca9bfcf36223820356217805d42991d4ad
```

### 4.2 Черновик генератора [порождено]

Файл: `bus/draft_1.md`

```
роль: генератор
раунд: 1
основано на: AGENTS.md, scenario/task.md, results/metrics.csv, WRITING.md

## Ограничения

Вывод о точности kNN photo-z неверен, если проверочная выборка отличается от B: при сдвиге к выборке C σ_NMAD возрастает до 0,053, а доля выбросов увеличивается с 1,1% до 6,4%. Вывод о смещении оценки неверен, если целевая популяция соответствует выборке D: среднее смещение Δz/(1+z) достигает −0,011, а σ_NMAD возрастает до 0,083. Вывод о стабильности метода неверен, если обучение проводится не на выборке Happy A: при переходе от B к D доля объектов с |Δz|/(1+z) > 0,15 возрастает с 1,1% до 15,4%. Вывод о применимости признаков feat1–feat5 неверен, если целевая выборка имеет иную природу, чем D: σ_NMAD достигает 0,083 при n = 74642. Вывод о качестве оценки неверен, если k ≠ 10: при k = 10 σ_NMAD для выборки C равен 0,053, а для D — 0,083.
```

### 4.3 Рецензия критика [написано]

Файл: `bus/review_1.md`

```
ВЕРДИКТ: принято

Роль: критик, раунд 1.
Проверки:
- text_tools_mcp.py --lint: findings = 0, замечаний по оборотам нет.
- paper_numbers_mcp.py --check: checked = 16, unmatched = 0, все числа из results/metrics.csv.
- Объём: 5 предложений (требование: 5–8) ✓.
- Структура: каждое предложение начинается с «Вывод … неверен, если…» ✓.
- Числа и выборки: σ_NMAD C=0,053, B/C outlier_frac=1,1%/6,4%, bias D=−0,011, σ_NMAD D=0,083, outlier_frac D=15,4%, n=74642, k=10 — все корректно привязаны к указанным выборкам и метрикам.
- Замечаний нет.
```

## 5. Исправление бага SHA-256

В `scenario/run_scenario.sh` функция `register` использовала
`cut -c1`, обрезая SHA-256 до одного символа. Исправлено на
`cut -c1-64`. Суммы в `bus/INDEX.md` и `evidence/claude/bus/INDEX.md`
обновлены на полные 64-символьные хеши.

## 6. Свидетельства из evidence

### 6.1 disconnect.txt

Фиксация обрыва связи: tmux-сеанс `hw3` создан, окно закрыто,
сеанс остался висеть.

### 6.2 mcp-protocol.txt

Результат проверки MCP: `paper_numcheck` — 6 проверено, 1 несовпадение
(`6,8 %` на строке 2 `paper/limitations_test.md` — число не из CSV).

### 6.3 check_mcp_stdio.py

Асинхронная проверка MCP по stdio: список инструментов, вызов
`paper_numcheck` на `paper/limitations_test.md`, проверка результата.

## 7. Воспроизведение из чистого клона

```bash
# Клонировать репозиторий
git clone <url>
cd hw3_photoz

# Переключиться на метку ДЗ 3
git checkout hw3

# Проверить инструменты
python3 tool/paper_numbers_mcp.py --selftest
python3 tool/text_tools_mcp.py --selftest

# Проверить числа в черновике
python3 tool/paper_numbers_mcp.py --check bus/draft_1.md

# Проверить обороты
python3 tool/text_tools_mcp.py --lint bus/draft_1.md

# Запустить сценарий (требует ai4science)
bash scenario/run_scenario.sh

# Проверить пакет
python3 check_hw3.py
```

## 8. Итог

Сценарий завершён в 1 раунд. Черновик принят критиком без замечаний.
Все числа из `results/metrics.csv`, оборотов нет. Баг SHA-256
исправлен, хеши обновлены.