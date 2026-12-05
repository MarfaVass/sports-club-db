-- ============================================================
-- Спортивный клуб — схема базы данных (SQLite 3)
-- Урок VPc03: Проектирование базы под задачу
--
-- Сущности: участники, тренеры, занятия, посещения,
-- виды абонементов, абонементы, оплаты.
-- Связи: 1-ко-многим через FK, M:M (участники <-> занятия)
-- развязана таблицей visits.
-- ============================================================

PRAGMA foreign_keys = ON;

-- ---------- Участники клуба ----------
CREATE TABLE members (
    id          INTEGER PRIMARY KEY,
    full_name   TEXT    NOT NULL,
    email       TEXT    NOT NULL UNIQUE,        -- уникальный e-mail участника
    phone       TEXT,
    birth_date  TEXT    NOT NULL,
    age         INTEGER NOT NULL
        CHECK (age >= 14),                               -- возраст >= 14 лет
    joined_date TEXT    NOT NULL
);

-- ---------- Тренеры ----------
CREATE TABLE trainers (
    id             INTEGER PRIMARY KEY,
    full_name      TEXT NOT NULL,
    phone          TEXT NOT NULL,
    specialization TEXT NOT NULL,
    hired_date     TEXT NOT NULL
);

-- ---------- Занятия (конкретные по расписанию) ----------
CREATE TABLE classes (
    id               INTEGER PRIMARY KEY,
    title            TEXT    NOT NULL,
    trainer_id       INTEGER NOT NULL,
    starts_at        TEXT    NOT NULL,            -- ISO: '2026-12-03T18:00:00'
    duration_min     INTEGER NOT NULL
                         CHECK (duration_min > 0),
    max_participants INTEGER NOT NULL
                         CHECK (max_participants > 0),
    room             TEXT    NOT NULL,
    FOREIGN KEY (trainer_id) REFERENCES trainers (id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- ---------- Посещения (развязка M:M участники <-> занятия) ----------
CREATE TABLE visits (
    id         INTEGER PRIMARY KEY,
    member_id  INTEGER NOT NULL,
    class_id   INTEGER NOT NULL,
    checked_in TEXT    NOT NULL,
    UNIQUE (member_id, class_id),                   -- на занятие нельзя записаться дважды
    FOREIGN KEY (member_id) REFERENCES members (id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (class_id)  REFERENCES classes (id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- ---------- Виды абонементов ----------
CREATE TABLE membership_types (
    id            INTEGER PRIMARY KEY,
    name          TEXT    NOT NULL UNIQUE,          -- «Месячный», «Годовой»...
    duration_days INTEGER NOT NULL
                      CHECK (duration_days > 0),
    price         REAL    NOT NULL
                      CHECK (price > 0)
);

-- ---------- Абонементы участников ----------
CREATE TABLE memberships (
    id        INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL,
    type_id   INTEGER NOT NULL,
    start_date TEXT   NOT NULL,
    end_date   TEXT   NOT NULL,
    CHECK (end_date > start_date),
    FOREIGN KEY (member_id) REFERENCES members (id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (type_id)   REFERENCES membership_types (id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- ---------- Оплаты ----------
CREATE TABLE payments (
    id            INTEGER PRIMARY KEY,
    member_id     INTEGER NOT NULL,
    membership_id INTEGER NOT NULL,
    amount        REAL    NOT NULL
                      CHECK (amount > 0),
    paid_at       TEXT    NOT NULL,
    method        TEXT    NOT NULL
                      CHECK (method IN ('card', 'cash', 'transfer')),
    FOREIGN KEY (member_id)     REFERENCES members (id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (membership_id) REFERENCES memberships (id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- ---------- Индексы для частых поисков (FK-поля и даты) ----------
CREATE INDEX idx_visits_member       ON visits (member_id);
CREATE INDEX idx_visits_class        ON visits (class_id);
CREATE INDEX idx_classes_trainer     ON classes (trainer_id);
CREATE INDEX idx_classes_starts_at   ON classes (starts_at);
CREATE INDEX idx_memberships_member  ON memberships (member_id);
