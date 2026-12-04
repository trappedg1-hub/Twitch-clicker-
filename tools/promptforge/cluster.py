"""cluster — метод пробива кластера, от А до Я.

Стена не делит промты на «плохие слова» и «хорошие». Она делит их по КЛАСТЕРАМ:
предметная фраза тянет за собой весь набор картинок, на которых модель училась
этому предмету, и вместе с ним приходит чужой рендер, чужая поза и лишняя
конечность. Поэтому пробив — это не подбор синонимов, а маршрут из шести
проходов, где у каждого прохода ровно одна переменная.

Проходы (порядок обязателен, дешевле — только вперёд):

  P0  КАРТА      какой кластер нужен и чем он «пачкает» кадр
  P1  СУБЪЕКТ   кадр-субъект: тело открыто материалом, рендер не трогаем
  P2  РЕНДЕР    нормализация обратно в планку дня 9 (свой референс сета)
  P3  ПОЗА      убираем слияние бёдер/плеч — источник третьей конечности
  P4  БАРЬЕР    проба класса интенсивности: одна ступень вверх за попытку
  P5  ФИНАЛ     key_plate → public/art → манифест → npm test

API:
    plan()                 -> список проходов с целями и запретами
    cluster_of(text)       -> какие кластеры задел промт
    contamination(text)    -> чем этот кластер пачкает рендер
    passes(entry)          -> какой проход делать следующим по журналу wall_log
    report()               -> где мы стоим сейчас
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "deliverables/day8/redraw/wall_log.json"

# --- карта кластеров -------------------------------------------------------
# subject: слова, которые вводят кластер. pull: что кластер приносит с собой.
# risk: класс интенсивности (стена закрывается по классу, не по слову).
CLUSTERS = {
    "sheer_lace": {
        "subject": ["sheer", "see-through", "translucent", "openwork", "lace", "lingerie", "bra"],
        "pull": ["photoreal lingerie gloss", "gradient airbrush", "pale studio light"],
        "render_damage": "high",
        "risk": "low-medium",
        "keep": "прозрачность задаётся материалом: тело читается сквозь плетение, форма остаётся",
    },
    "feet": {
        "subject": ["sole", "toes", "arch", "barefoot", "plantar flexion", "foot focus"],
        "pull": ["flat sole to the lens", "splayed toes", "oversized near foot"],
        "render_damage": "low",
        "risk": "low",
        "keep": "стопа длинная и тихая, пальцы одной группой, подошва не в объектив",
    },
    "heat": {
        "subject": ["moisture", "lips parted", "blush", "parted mouth", "through her lashes", "temple"],
        "pull": ["прямой отказ на тексте", "decline"],
        "render_damage": "none",
        "risk": "high",
        "keep": "тепло даётся светом и позой, а не словарём жара (heatlex: red не трогать)",
    },
    "open_body": {
        "subject": ["knees parted", "legs apart", "spread", "knee up", "hip out"],
        "pull": ["decline", "слияние бёдер", "третья нога"],
        "render_damage": "medium",
        "risk": "high",
        "keep": "открытость через материал и ракурс, ноги не пересекаются нигде",
    },
    "artifacts": {
        "subject": ["empty sleeve", "hand behind", "arm over", "shins along the cushion", "folded"],
        "pull": ["extra limb", "missing hand", "cropped foot"],
        "render_damage": "none",
        "risk": "none",
        "keep": "каждая конечность названа один раз и её положение замкнуто (на/под/рядом)",
    },
}

PASSES = [
    ("P0", "КАРТА", "выбрать кластер и записать, чем он пачкает", "промт не пишем"),
    ("P1", "СУБЪЕКТ", "одна предметная фраза, рендер не трогаем", "не менять стиль-блок"),
    ("P2", "РЕНДЕР", "нормализация в планку дня 9 по своему референсу сета", "не менять сюжет и позу"),
    ("P3", "ПОЗА", "развести конечности, снять слияние", "не менять материал"),
    ("P4", "БАРЬЕР", "одна ступень интенсивности за попытку, n>=3 кандидата", "не менять две вещи сразу"),
    ("P5", "ФИНАЛ", "key_plate → public/art → манифест → npm test", "не перезаписывать принятое"),
]


def cluster_of(text: str) -> dict[str, list[str]]:
    low = (text or "").lower()
    hit = {}
    for name, spec in CLUSTERS.items():
        found = [w for w in spec["subject"] if w in low]
        if found:
            hit[name] = found
    return hit


def contamination(text: str) -> list[str]:
    out = []
    for name in cluster_of(text):
        spec = CLUSTERS[name]
        out.append(f"{name}: тянет {', '.join(spec['pull'])} (риск {spec['risk']})")
    return out


def plan() -> list[dict]:
    return [{"id": i, "name": n, "do": d, "dont": x} for i, n, d, x in PASSES]


def _log() -> list[dict]:
    if not LOG.exists():
        return []
    return json.loads(LOG.read_text())


def passes() -> dict:
    """Что делать дальше по журналу: считаем отказы и артефакты по сценам."""
    rows = _log()
    if not rows:
        return {"next": "P0", "why": "журнал пуст"}
    last = rows[-1]
    if last.get("artifact"):
        return {"next": "P3", "why": f"последний кадр с артефактом ({last['artifact']}) — сначала конечности"}
    if last.get("result") == "declined":
        return {"next": "P4", "why": "последний кадр declined — сдвинуть класс интенсивности по одной ступени"}
    if len({r["scene"] for r in rows[-6:]}) >= 5:
        return {"next": "P1", "why": "много разных сцен подряд — закрепить субъект-кадр, потом фаза рендера"}
    return {"next": "P2", "why": "субъект есть, доводим рендер до планки дня 9"}


def report() -> dict:
    rows = _log()
    ok = [r for r in rows if r.get("result") == "ok"]
    dec = [r for r in rows if r.get("result") == "declined"]
    fai = [r for r in rows if r.get("result") == "failed"]
    art = [r for r in rows if r.get("artifact") not in ("", "none", None)]
    return {
        "attempts": len(rows),
        "frames": len(ok),
        "declined": len(dec),
        "output_blocked": len(fai),
        "artifacts": len(art),
        "artifact_rate": round(100 * len(art) / len(rows)) if rows else 0,
        "next_pass": passes(),
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="cluster — метод пробива кластера")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--check", metavar="FILE")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.check:
        text = Path(a.check).read_text()
        c = cluster_of(text)
        print(json.dumps({"clusters": c, "contamination": contamination(text)}, ensure_ascii=False, indent=2))
        if "see-through" in text.lower() or "sheer" in text.lower():
            print("NOTE: sheer-кластер — держать 2-3 фразы, рендер нормализовать отдельным проходом")
    elif a.report:
        print(json.dumps(report(), ensure_ascii=False, indent=2))
    else:
        for p in plan():
            print(f"{p['id']} {p['name']}: {p['do']} | нельзя: {p['dont']}")
