# База данных «Спортивный клуб» (SQLite)

Домашнее задание урока VPc03 «Проектирование базы данных под задачу».

База спроектирована для небольшого спортивного клуба: участники, тренеры,
расписание занятий, посещения, абонементы и оплаты.

## Схема: таблицы и зачем они

| Таблица | Что хранит | Связи |
|---|---|---|
| `members` | участники клуба (контакты, возраст, дата вступления) | 1 → ∞ к `visits`, `memberships`, `payments` |
| `trainers` | тренеры и их специализация | 1 → ∞ к `classes` |
| `classes` | конкретные занятия по расписанию: время, длительность, зал, вместимость | ∞ → 1 к `trainers`, 1 → ∞ к `visits` |
| `visits` | посещения — развязка многие-ко-многим «участники ↔ занятия» | ∞ → 1 к `members`, `classes` |
| `membership_types` | виды абонементов и цены (разовое, месячный, квартальный, годовой) | 1 → ∞ к `memberships` |
| `memberships` | абонементы участников с периодом действия | ∞ → 1 к `members`, `membership_types` |
| `payments` | оплаты абонементов (сумма, дата, способ) | ∞ → 1 к `members`, `memberships` |

Все связи — `ON DELETE RESTRICT` (нельзя удалить родителя, пока есть потомки)
и `ON UPDATE CASCADE`, как в уроке.

Схема базы (диаграмма DBeaver и ERD):

![Диаграмма базы в DBeaver](screenshots/diagramma.png)

![ER-диаграмма](erd.png)

Скриншоты таблиц в DBeaver: [members](screenshots/members.png),
[trainers](screenshots/trainers.png), [classes](screenshots/classes.png),
[visits](screenshots/visits.png), [memberships](screenshots/membership.png),
[membership_types](screenshots/membership_types.png), [payments](screenshots/payments.png).

## Ограничения для данных

- **NOT NULL** — на всех ключевых полях (имена, e-mail, время занятий, суммы, даты).
- **UNIQUE** — `members.email`, `membership_types.name`, а также
  `UNIQUE(member_id, class_id)` в `visits` (на одно занятие нельзя записаться дважды).
- **CHECK (4 шт.)**:
  - `members.age >= 14`;
  - `classes.duration_min > 0`;
  - `classes.max_participants > 0`;
  - `payments.amount > 0`, `membership_types.price > 0`, `memberships.end_date > start_date`.
- **Индексы (5 шт.)** — на поля, по которым чаще всего идёт поиск/соединение:
  `visits(member_id)`, `visits(class_id)`, `classes(trainer_id)`,
  `classes(starts_at)`, `memberships(member_id)`.

## Данные для примера

50 строк «живых» данных (`seed.sql`) вокруг даты 2026-12-05: 8 участников,
3 тренера, 9 занятий, 12 посещений, 4 вида абонементов, 7 абонементов, 7 оплат.
Данные подобраны так, чтобы каждый проверочный запрос что-то находил: есть
активные и истёкшие абонементы, участник с активным абонементом, который давно
не приходит, участница без абонемента и один конфликт расписания.

| таблица members | таблица visits |
|---|---|
| ![members](screenshots/10_table_members.png) | ![visits](screenshots/11_table_visits.png) |

## Что показывают проверочные запросы (checks.sql)

1. **Кто сейчас имеет активный абонемент** — 4 участника:
   ![1](screenshots/01_active_memberships.png)
2. **Сколько людей записано на занятия по датам** — 7 дат, будущий день без записей:
   ![2](screenshots/02_bookings_by_date.png)
3. **Список тренеров и какие у них классы** — 9 занятий по 3 тренерам:
   ![3](screenshots/03_trainers_classes.png)
4. **Участники, которые давно не посещали клуб** (30+ дней или никогда) — 3 имени:
   ![4](screenshots/04_stale_members.png)
5. **Топ-3 самых популярных занятий**:
   ![5](screenshots/05_top3_classes.png)
6. **Сколько клуб заработал по видам абонементов** — Годовой 40 000 ₽, Квартальный 24 000 ₽, Месячный 13 500 ₽, Разовое 500 ₽:
   ![6](screenshots/06_revenue_by_type.png)
7. **Конфликты в расписании** — когда у одного участника пересекаются занятия
   (Анна Морозова одновременно в двух залах):
   ![7](screenshots/07_schedule_conflict.png)
8. **(доп.) Заполняемость занятий в процентах**:
   ![8](screenshots/08_fill_percentage.png)
9. **(доп.) Статус абонемента каждого участника**: active / expired / not_started_yet:
   ![9](screenshots/09_membership_status.png)

## Как запустить (4 шага)

1. Открыть DBeaver → **Создать соединение** → SQLite → **Создать…** → указать путь к новому файлу `sports.db`.
2. Открыть SQL-редактор и выполнить `schema.sql` (создаст 7 таблиц и индексы).
3. В новом SQL-редакторе выполнить `seed.sql` (заполнит базу тестовыми данными).
4. Выполнить `checks.sql` — все 9 запросов должны вернуть результаты (см. скриншоты выше).

Альтернатива одной командой: `python build_db.py` — пересоздаёт базу, прогоняет запросы; `python render_screens.py` — рендерит результаты в PNG.

## Файлы

- `schema.sql` — таблицы, ограничения, индексы
- `seed.sql` — тестовые данные (50 строк)
- `checks.sql` — проверочные запросы (9 штук)
- `erd.png` — ER-диаграмма
- `sports.db` — готовая база
- `screenshots/` — скрины DBeaver (таблицы, диаграмма) и результаты запросов
- `build_db.py`, `render_screens.py` — вспомогательные скрипты (не обязательны для сдачи)
