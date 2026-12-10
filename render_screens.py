# -*- coding: utf-8 -*-
"""Рендер результатов проверочных запросов и таблиц данных в PNG (screenshots/)."""
import sqlite3
import os
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "screenshots")
os.makedirs(OUT, exist_ok=True)
conn = sqlite3.connect(os.path.join(BASE, "sports.db"))

# Дата проверки — параметр, чтобы результаты не зависели от текущей даты
# (замечание ревьюера: date('now') даёт разные результаты после смены даты).
CHECK_DATE = "2026-12-05"

QUERIES = [
    ("01_active_memberships",
     f"1. Активные абонементы на дату проверки ({CHECK_DATE})",
     f"""SELECT m.full_name, mt.name AS membership_type, ms.start_date, ms.end_date
        FROM memberships ms
        JOIN members m ON m.id = ms.member_id
        JOIN membership_types mt ON mt.id = ms.type_id
        WHERE date('{CHECK_DATE}') BETWEEN ms.start_date AND ms.end_date
        ORDER BY ms.end_date"""),
    ("02_bookings_by_date",
     "2. Записаны на занятия, по датам",
     """SELECT date(c.starts_at) AS day, COUNT(v.id) AS bookings
        FROM classes c
        LEFT JOIN visits v ON v.class_id = c.id
        GROUP BY day
        ORDER BY day"""),
    ("03_trainers_classes",
     "3. Тренеры и их занятия",
     """SELECT t.full_name AS trainer, t.specialization, c.title AS class_title, c.starts_at, c.room
        FROM trainers t
        LEFT JOIN classes c ON c.trainer_id = t.id
        ORDER BY t.id, c.starts_at"""),
    ("04_stale_members",
     "4. Давние непосещения (>30 дней или никогда)",
     """SELECT m.id, m.full_name, date(MAX(v.checked_in)) AS last_visit
        FROM members m
        LEFT JOIN visits v ON v.member_id = m.id
        GROUP BY m.id, m.full_name
        HAVING last_visit IS NULL OR last_visit < date('now', '-30 days')
        ORDER BY last_visit"""),
    ("05_top3_classes",
     "5. Топ-3 популярных занятия",
     """SELECT c.id, c.title, COUNT(v.id) AS bookings
        FROM classes c
        JOIN visits v ON v.class_id = c.id
        GROUP BY c.id
        ORDER BY bookings DESC, c.id
        LIMIT 3"""),
    ("06_revenue_by_type",
     "6. Выручка по видам абонементов",
     """SELECT mt.name AS membership_type, COUNT(p.id) AS payments_count, SUM(p.amount) AS total_revenue
        FROM payments p
        JOIN memberships ms ON ms.id = p.membership_id
        JOIN membership_types mt ON mt.id = ms.type_id
        GROUP BY mt.id
        ORDER BY total_revenue DESC"""),
    ("07_schedule_conflict",
     "7. Конфликт расписания: пересечение занятий у одного участника",
     """SELECT m.full_name AS member, c1.title AS class_1,
               time(c1.starts_at) AS from_1,
               time(c1.starts_at, '+' || c1.duration_min || ' minutes') AS to_1,
               c1.room AS room_1, c2.title AS class_2,
               time(c2.starts_at) AS from_2, c2.room AS room_2,
               date(c1.starts_at) AS day
        FROM visits v1
        JOIN visits v2 ON v1.member_id = v2.member_id AND v1.class_id < v2.class_id
        JOIN classes c1 ON c1.id = v1.class_id
        JOIN classes c2 ON c2.id = v2.class_id
        JOIN members m ON m.id = v1.member_id
        WHERE date(c1.starts_at) = date(c2.starts_at)
          AND time(c1.starts_at) < time(c2.starts_at, '+' || c2.duration_min || ' minutes')
          AND time(c2.starts_at) < time(c1.starts_at, '+' || c1.duration_min || ' minutes')"""),
    ("08_fill_percentage",
     "8. Заполняемость занятий (доп.)",
     """SELECT c.title, c.max_participants, COUNT(v.id) AS bookings,
               ROUND(100.0 * COUNT(v.id) / c.max_participants, 1) AS fill_pct
        FROM classes c
        LEFT JOIN visits v ON v.class_id = c.id
        GROUP BY c.id
        ORDER BY fill_pct DESC, c.starts_at"""),
    ("09_membership_status",
     f"9. Статус абонемента каждого участника на {CHECK_DATE} (доп.)",
     f"""SELECT m.full_name AS member, mt.name AS membership_type, ms.start_date, ms.end_date,
               CASE WHEN date('{CHECK_DATE}') >= ms.start_date AND date('{CHECK_DATE}') <= ms.end_date THEN 'active'
                    WHEN date('{CHECK_DATE}') < ms.start_date THEN 'not_started_yet'
                    ELSE 'expired' END AS status
        FROM members m
        JOIN memberships ms ON ms.member_id = m.id
        JOIN membership_types mt ON mt.id = ms.type_id
        ORDER BY m.full_name, ms.start_date"""),
    ("10_table_members",
     "Таблица members",
     "SELECT * FROM members"),
    ("11_table_visits",
     "Таблица visits (развязка «участники <-> занятия»)",
     "SELECT * FROM visits"),
]

HEADER_BG = "#2b6cb0"
ROW_BG_A = "#f7fafc"
ROW_BG_B = "#e8eef7"


def render(name, title, sql):
    cur = conn.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = [[str(x) for x in r] for r in cur.fetchall()]
    n, m = len(rows), len(cols)
    # ширины колонок по длине содержимого, нормированные к 1
    width_chars = []
    for i, c in enumerate(cols):
        longest = max([len(c)] + [len(r[i]) for r in rows])
        width_chars.append(min(longest, 34) + 7)
    total = sum(width_chars)
    col_widths = [w / total for w in width_chars]
    fig_w = max(6.0, min(13.0, total * 0.085))
    fig_h = max(1.6, 0.8 + (n + 1) * 0.30)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.axis("off")
    ax.set_title(title, fontsize=11, loc="left", pad=10, color="#1a365d")
    tbl = ax.table(
        cellText=rows,
        colLabels=cols,
        colWidths=col_widths,
        cellLoc="left",
        loc="upper center",
        bbox=[0, 0, 1, 1],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9)
    for (r, c), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor(HEADER_BG)
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor(ROW_BG_A if r % 2 else ROW_BG_B)
        cell.set_edgecolor("#cbd5e0")
    path = os.path.join(OUT, f"{name}.png")
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"{name}.png  ({n} строк)")


for name, title, sql in QUERIES:
    render(name, title, sql)
conn.close()
print("Готово:", OUT)
