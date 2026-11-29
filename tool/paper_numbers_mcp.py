"""paper_numbers_mcp — сверка чисел текста статьи с файлом результатов (проект kNN photo-z).

Потребность: правило WRITING.md §3.1 «число в тексте — из файла результатов». Модель при
написании раздела округляет, путает выборки и проценты с долями; сама этого не замечает.
Инструмент `paper_numcheck` находит в тексте все числа и для каждого ищет значение в CSV
результатов, которое даёт это число при округлении до того же числа знаков (как доля или
в процентах). Числа без совпадения — кандидаты в ошибки.

Проверка без агента:   python tool/paper_numbers_mcp.py --selftest
Из командной строки:   python tool/paper_numbers_mcp.py --check paper/limitations.md [results/metrics.csv]
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

try:                       # пакет mcp 1.x
    from mcp.server.fastmcp import FastMCP
except ImportError:
    try:                   # пакет mcp 2.x
        from mcp.server.mcpserver import MCPServer as FastMCP
    except ImportError:    # без пакета mcp работают режимы --selftest и --check
        class FastMCP:     # type: ignore[no-redef]
            def __init__(self, name: str) -> None:
                self.name = name

            def tool(self):
                return lambda f: f

            def run(self) -> None:
                sys.exit("нет пакета mcp: запускайте интерпретатором из окружения учебного агента")

mcp = FastMCP("paper-numbers")

# число: знак, целая часть (возможно с пробелами-разделителями тысяч), дробная через , или .
NUM = re.compile(r"(?<![\w.,])([−-]?\d{1,3}(?:[  ]\d{3})+|[−-]?\d+)(?:[.,](\d+))?(?![\w])(\s*%)?")


def numbers_in(text: str) -> list[dict]:
    """Числа текста: строка, исходная запись, значение, знаков после запятой, процент ли."""
    out = []
    for no, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(("роль:", "раунд:", "основано на:", "#")):
            continue                                   # служебные строки шины и заголовки
        for m in NUM.finditer(line):
            whole = re.sub(r"[  ]", "", m.group(1)).replace("−", "-")
            frac = m.group(2) or ""
            out.append({"line": no, "text": m.group(0).strip(),
                        "value": float(f"{whole}.{frac}" if frac else whole),
                        "decimals": len(frac), "percent": bool(m.group(3))})
    return out


def csv_values(path: Path) -> list[tuple[float, str]]:
    """Все числовые ячейки CSV с подписью «строка/столбец»."""
    vals = []
    with path.open(encoding="utf-8") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=1):
            label = row.get("sample") or row.get("variant") or str(i)
            for col, cell in row.items():
                try:
                    vals.append((float(cell), f"{label}/{col}"))
                except (TypeError, ValueError):
                    pass
    return vals


def match(num: dict, vals: list[tuple[float, str]]) -> str | None:
    """Подпись ячейки, которая при округлении даёт число текста, или None."""
    d, x = num["decimals"], num["value"]
    for v, label in vals:
        scales = (100.0,) if num["percent"] else (1.0, 100.0)   # «1,1» без % — доля или проценты
        for s in scales:
            for cand in (v * s, abs(v * s)):
                if round(cand, d) == round(x, d) or abs(cand - x) < 0.5 * 10 ** (-d) + 1e-12:
                    return label + (" ×100" if s == 100.0 else "")
    return None


@mcp.tool()
def paper_numcheck(path: str, results: str = "results/metrics.csv", ignore: list[str] | None = None) -> str:
    """Сверить все числа в тексте статьи (раздел .md, .tex, .txt) с файлом результатов CSV.
    Вызывать каждый раз, когда нужно проверить, что числа в черновике, разделе статьи или
    отчёте взяты из результатов: перед сдачей раздела, при рецензии черновика, после правки
    чисел. Число совпадает, если какая-то ячейка CSV даёт его при округлении до тех же знаков
    (как доля или ×100 в процентах; знак у смещения может быть опущен).

    path — путь к проверяемому тексту относительно папки проекта.
    results — путь к CSV с результатами (по умолчанию results/metrics.csv).
    ignore — записи чисел, которые не нужно проверять (номера разделов, годы), например ["2026"].
    Возвращает JSON: checked — сколько чисел проверено, unmatched — число без совпадения,
    items — список {line, text, source}; source = ячейка CSV или null. Файлы не меняются.
    """
    f, r = Path(path).expanduser(), Path(results).expanduser()
    for p in (f, r):
        if not p.is_file():
            return json.dumps({"error": f"нет файла {p}"}, ensure_ascii=False)
    vals = csv_values(r)
    items = []
    for n in numbers_in(f.read_text(encoding="utf-8", errors="replace")):
        if n["text"] in (ignore or []):
            continue
        items.append({"line": n["line"], "text": n["text"], "source": match(n, vals)})
    bad = [i for i in items if i["source"] is None]
    return json.dumps({"file": path, "results": results, "checked": len(items),
                       "unmatched": len(bad), "items": items}, ensure_ascii=False, indent=1)


def selftest() -> None:
    import tempfile
    d = Path(tempfile.mkdtemp())
    (d / "m.csv").write_text("sample,n,k,bias,sigma_nmad,outlier_frac\n"
                             "B,74900,10,0.000403,0.021616,0.011081\n"
                             "D,74642,10,-0.011154,0.083006,0.154404\n", encoding="utf-8")
    (d / "t.md").write_text("роль: генератор\n"
                            "На D σ_NMAD = 0,083, доля выбросов 15,4 %, смещение −0,0112.\n"
                            "На B выборка 74 900 объектов, k = 10, выбросов 1,2 %.\n", encoding="utf-8")
    res = json.loads(paper_numcheck(str(d / "t.md"), str(d / "m.csv")))
    got = {i["text"]: i["source"] for i in res["items"]}
    assert got["0,083"] == "D/sigma_nmad" and got["15,4 %"] == "D/outlier_frac ×100", got
    assert got["−0,0112"] == "D/bias" and got["74 900"] == "B/n" and got["10"], got
    assert got["1,2 %"] is None and res["unmatched"] == 1, got           # верно было бы 1,1 %
    assert "error" in json.loads(paper_numcheck(str(d / "нет.md"), str(d / "m.csv")))
    print("paper_numcheck: проверки пройдены; пример:", json.dumps(res["items"][-1], ensure_ascii=False))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif "--check" in sys.argv:
        a = sys.argv[sys.argv.index("--check") + 1:]
        out = paper_numcheck(a[0], a[1] if len(a) > 1 else "results/metrics.csv")
        print(out)
        sys.exit(1 if json.loads(out).get("unmatched", 1) else 0)
    else:
        mcp.run()
