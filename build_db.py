# -*- coding: utf-8 -*-
"""
Сборка базы «Спортивный клуб»:
1) применяет schema.sql и seed.sql к sports.db;
2) прогоняет все запросы из checks.sql и печатает результаты;
3) рисует ER-диаграмму в erd.png.
"""
import sqlite3
import os
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "sports.db")


def build_db():
    if os.path.exists(DB):
        os.remove(DB)
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = ON")
    with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        conn.executescript(f.read())
    with open(os.path.join(BASE, "seed.sql"), encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    ok1 = conn.execute("PRAGMA foreign_key_check").fetchall()
    ok2 = conn.execute("PRAGMA integrity_check").fetchone()
    print("foreign_key_check:", ok1 or "OK")
    print("integrity_check  :", ok2[0])
    counts = {
        t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("members", "trainers", "classes", "visits",
                  "membership_types", "memberships", "payments")
    }
    print("строк в таблицах:", counts, "| всего:", sum(counts.values()))
    conn.close()


def run_checks():
    conn = sqlite3.connect(DB)
    with open(os.path.join(BASE, "checks.sql"), encoding="utf-8") as f:
        script = f.read()
    for chunk in script.split(";"):
        stmt = chunk.strip()
        if not stmt:
            continue
        # убираем комментарии, оставляем только SELECT-запросы
        stmt = "\n".join(l for l in stmt.splitlines() if not l.strip().startswith("--"))
        if not stmt.strip().upper().startswith("SELECT"):
            continue
        print("\n" + "=" * 70)
        print(stmt.splitlines()[0].lstrip("- ")[:70])
        cur = conn.execute(stmt)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        print(" | ".join(cols))
        for r in rows:
            print(" | ".join(str(x) for x in r))
        print(f"({len(rows)} строк)")
    conn.close()


# ------------------------------------------------ ER-диаграмма
TABLES = {
    "members": (
        (0.4, 7.6), ["id PK", "full_name", "email UNIQUE", "phone", "birth_date", "age CHECK(>=14)", "joined_date"],
    ),
    "trainers": (
        (0.4, 1.0), ["id PK", "full_name", "phone", "specialization", "hired_date"],
    ),
    "classes": (
        (5.2, 7.9), ["id PK", "title", "trainer_id FK", "starts_at", "duration_min", "max_participants", "room"],
    ),
    "visits": (
        (5.2, 4.4), ["id PK", "member_id FK", "class_id FK", "checked_in", "UNIQUE(member, class)"],
    ),
    "memberships": (
        (5.2, 0.8), ["id PK", "member_id FK", "type_id FK", "start_date", "end_date"],
    ),
    "membership_types": (
        (10.6, 1.0), ["id PK", "name UNIQUE", "duration_days", "price"],
    ),
    "payments": (
        (10.6, 4.4), ["id PK", "member_id FK", "membership_id FK", "amount", "paid_at", "method"],
    ),
}

RELATIONS = [
    # (таблица с FK, колонка FK, целевая таблица, сторона источника, сторона цели)
    ("classes",    "trainer_id",       "trainers",          "left",   "right"),
    ("visits",     "member_id",        "members",           "left",   "right"),
    ("visits",     "class_id",         "classes",           "top",    "bottom"),
    ("memberships","member_id",        "members",           "left",   "bottom"),
    ("memberships","type_id",          "membership_types",  "right",  "left"),
    ("payments",   "member_id",        "members",           "top",    "right"),
    ("payments",   "membership_id",    "memberships",       "bottom", "right"),
]

BOX_W = 3.4
LINE_H = 0.42


def draw_erd(path):
    fig, ax = plt.subplots(figsize=(16, 11))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 11.6)
    ax.axis("off")
    ax.set_title("Sports Club — ER diagram (SQLite)", fontsize=16, pad=20)

    anchors = {}
    for name, ((x, y), fields) in TABLES.items():
        h = 0.6 + LINE_H * len(fields)
        ax.add_patch(Rectangle((x, y), BOX_W, h, facecolor="#eaf2fb",
                               edgecolor="#2b6cb0", linewidth=2, zorder=2,
                               joinstyle="round"))
        ax.add_patch(Rectangle((x, y + h - 0.6), BOX_W, 0.6, facecolor="#2b6cb0",
                               edgecolor="#2b6cb0", zorder=3))
        ax.text(x + BOX_W / 2, y + h - 0.3, name, ha="center", va="center",
                color="white", fontsize=11, fontweight="bold", zorder=4)
        for i, fld in enumerate(fields):
            ax.text(x + 0.14, y + h - 0.6 - 0.42 * (i + 0.5), fld,
                    ha="left", va="center", fontsize=9,
                    family="monospace", zorder=4)
        anchors[name] = {
            "left":   (x, y + h / 2),
            "right":  (x + BOX_W, y + h / 2),
            "top":    (x + BOX_W / 2, y + h),
            "bottom": (x + BOX_W / 2, y),
        }

    for src, _fk, dst, s_side, d_side in RELATIONS:
        p1 = anchors[src][s_side]
        p2 = anchors[dst][d_side]
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-",
                                     color="#c05621", linewidth=1.6, zorder=1,
                                     connectionstyle="arc3,rad=0.06"))
        # метки кардинальности: у источника (где FK) — «много», у цели — «один»
        ax.text(p1[0] + 0.18, p1[1] + 0.22, "∞", fontsize=10, color="#c05621",
                fontweight="bold", zorder=5)
        ax.text(p2[0] - 0.3, p2[1] + 0.22, "1", fontsize=10, color="#c05621",
                fontweight="bold", zorder=5)

    ax.text(0.4, 0.25, "Связи один-ко-многим: ON DELETE RESTRICT, ON UPDATE CASCADE",
            fontsize=10, color="#555555")
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    print("\nerd.png сохранён:", path)


if __name__ == "__main__":
    build_db()
    run_checks()
    draw_erd(os.path.join(BASE, "erd.png"))
