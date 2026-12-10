-- ============================================================
-- Спортивный клуб — проверочные запросы (SQLite 3)
-- Дата проверки задаётся ПАРАМЕТРОМ, а не date('now'):
-- благодаря этому результаты одни и те же в любой день запуска.
-- Меняется дата в одном месте — см. таблицу params ниже
-- (данные в seed.sql собраны вокруг 2026-12-05).
--
-- Как работает: params — временная таблица «имя = значение»,
-- запросы достают дату скалярным подзапросом
--   (SELECT value FROM params WHERE key = 'check_date')
-- Это самый переносимый способ параметризации: скрипт работает
-- и в DBeaver, и в sqlite3 CLI без привязок переменных.
-- ============================================================

DROP TABLE IF EXISTS params;  -- temp при перезапуске того же коннекта
CREATE TEMP TABLE params (
    key   TEXT PRIMARY KEY,
    value TEXT
);
INSERT INTO params (key, value) VALUES ('check_date', '2026-12-05');

-- ---------- 1. Кто сейчас имеет активный абонемент ----------
SELECT m.full_name,
       mt.name     AS membership_type,
       ms.start_date,
       ms.end_date
FROM memberships ms
JOIN members           m  ON m.id  = ms.member_id
JOIN membership_types  mt ON mt.id = ms.type_id
WHERE (SELECT value FROM params WHERE key = 'check_date')
          BETWEEN ms.start_date AND ms.end_date
ORDER BY ms.end_date;
-- Ожидаем: Елена Волкова (до 2026-12-25), Анна Морозова (до 2026-12-10),
-- Иван Петров (годовой, до 2027-01-14), Никита Романов (до 2026-12-30).

-- ---------- 2. Сколько людей записано на занятия по датам ----------
SELECT date(c.starts_at) AS day,
       COUNT(v.id)       AS bookings
FROM classes c
LEFT JOIN visits v ON v.class_id = c.id
GROUP BY day
ORDER BY day;
-- Ожидаем: 2026-12-08 — 0 записей (занятие ещё в будущем).

-- ---------- 3. Список тренеров и какие у них классы ----------
SELECT t.full_name    AS trainer,
       t.specialization,
       c.title        AS class_title,
       c.starts_at,
       c.room
FROM trainers t
LEFT JOIN classes c ON c.trainer_id = t.id
ORDER BY t.id, c.starts_at;

-- ---------- 4. Участники, которые давно не посещали клуб ----------
-- (последнее посещение больше 30 дней назад, либо не посещали вовсе)
SELECT m.id,
       m.full_name,
       date(MAX(v.checked_in)) AS last_visit
FROM members m
LEFT JOIN visits v ON v.member_id = m.id
GROUP BY m.id, m.full_name
HAVING last_visit IS NULL
    OR last_visit < date((SELECT value FROM params WHERE key = 'check_date'), '-30 days')
ORDER BY last_visit;
-- Ожидаем: Сергей Иванов (2026-10-20), Никита Романов (2026-10-20),
-- Татьяна Ким (NULL — ни разу не посещала).

-- ---------- 5. Топ-3 самых популярных занятий ----------
SELECT c.id,
       c.title,
       COUNT(v.id) AS bookings
FROM classes c
JOIN visits v ON v.class_id = c.id
GROUP BY c.id
ORDER BY bookings DESC, c.id
LIMIT 3;
-- Ожидаем: Утренняя йога (3), Силовая тренировка (2), Вечерняя йога (2).

-- ---------- 6. Сколько клуб заработал по видам абонементов ----------
SELECT mt.name              AS membership_type,
       COUNT(p.id)          AS payments_count,
       SUM(p.amount)        AS total_revenue
FROM payments p
JOIN memberships ms      ON ms.id  = p.membership_id
JOIN membership_types mt ON mt.id  = ms.type_id
GROUP BY mt.id
ORDER BY total_revenue DESC;
-- Ожидаем: Годовой 40000, Квартальный 24000, Месячный 9000, Разовое 500.

-- ---------- 7. Конфликты в расписании: у одного участника пересекаются занятия ----------
SELECT m.full_name          AS member,
       c1.title             AS class_1,
       time(c1.starts_at)   AS from_1,
       time(c1.starts_at, '+' || c1.duration_min || ' minutes') AS to_1,
       c1.room              AS room_1,
       c2.title             AS class_2,
       time(c2.starts_at)   AS from_2,
       c2.room              AS room_2,
       date(c1.starts_at)   AS day
FROM visits v1
JOIN visits v2  ON v1.member_id = v2.member_id
               AND v1.class_id  < v2.class_id
JOIN classes c1 ON c1.id = v1.class_id
JOIN classes c2 ON c2.id = v2.class_id
JOIN members m  ON m.id  = v1.member_id
WHERE date(c1.starts_at) = date(c2.starts_at)
  AND time(c1.starts_at) < time(c2.starts_at, '+' || c2.duration_min || ' minutes')
  AND time(c2.starts_at) < time(c1.starts_at, '+' || c1.duration_min || ' minutes');
-- Ожидаем: Анна Морозова, 2026-12-03, Силовая тренировка (18:00–19:30)
-- и Кроссфит (18:30–19:30).

-- ---------- 8. Дополнительный: средняя заполняемость занятий ----------
SELECT c.title,
       c.max_participants,
       COUNT(v.id) AS bookings,
       ROUND(100.0 * COUNT(v.id) / c.max_participants, 1) AS fill_pct
FROM classes c
LEFT JOIN visits v ON v.class_id = c.id
GROUP BY c.id
ORDER BY fill_pct DESC, c.starts_at;

-- ---------- 9. Дополнительный: статус абонемента каждого участника ----------
SELECT m.full_name       AS member,
       mt.name           AS membership_type,
       ms.start_date,
       ms.end_date,
       CASE
           WHEN date((SELECT value FROM params WHERE key = 'check_date')) >= ms.start_date
                AND date((SELECT value FROM params WHERE key = 'check_date')) <= ms.end_date
               THEN 'active'
           WHEN date((SELECT value FROM params WHERE key = 'check_date')) <  ms.start_date
               THEN 'not_started_yet'
           ELSE 'expired'
       END               AS status
FROM members m
JOIN memberships ms ON ms.member_id = m.id
JOIN membership_types mt ON mt.id = ms.type_id
ORDER BY m.full_name, ms.start_date;
