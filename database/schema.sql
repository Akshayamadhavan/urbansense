-- UrbanSense Database Schema
-- SQLite (works with Python built-in sqlite3 - no installation needed!)

-- ── Departments ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS departments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    category    TEXT NOT NULL,         -- maps to ML category
    email       TEXT,
    phone       TEXT,
    head_name   TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ── Users ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    email        TEXT NOT NULL UNIQUE,
    password     TEXT NOT NULL,        -- bcrypt hashed
    phone        TEXT,
    address      TEXT,
    is_active    INTEGER DEFAULT 1,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ── Admin ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admins (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    password    TEXT NOT NULL,
    role        TEXT DEFAULT 'admin',  -- admin | superadmin
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ── Locations ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS locations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    latitude    REAL NOT NULL,
    longitude   REAL NOT NULL,
    address     TEXT,
    ward        TEXT,
    city        TEXT DEFAULT 'City',
    pincode     TEXT
);

-- ── Complaints ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS complaints (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_no    TEXT NOT NULL UNIQUE,  -- e.g. US-2024-00001
    user_id         INTEGER NOT NULL,
    title           TEXT NOT NULL,
    description     TEXT NOT NULL,
    category        TEXT NOT NULL,         -- ML predicted
    priority        TEXT NOT NULL,         -- high / medium / low
    status          TEXT DEFAULT 'pending',-- pending/assigned/in_progress/resolved/closed
    department_id   INTEGER,
    location_id     INTEGER,
    image_path      TEXT,                  -- uploaded image filename
    ml_confidence   REAL,
    submitted_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    assigned_at     DATETIME,
    resolved_at     DATETIME,
    FOREIGN KEY (user_id)       REFERENCES users(id),
    FOREIGN KEY (department_id) REFERENCES departments(id),
    FOREIGN KEY (location_id)   REFERENCES locations(id)
);

-- ── Complaint Status Log ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS complaint_status_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id  INTEGER NOT NULL,
    old_status    TEXT,
    new_status    TEXT NOT NULL,
    changed_by    TEXT NOT NULL,   -- 'admin' or 'system'
    remarks       TEXT,
    changed_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(id)
);

-- ── Seed Departments ──────────────────────────────────────────────────────
INSERT OR IGNORE INTO departments (name, category, email, phone, head_name) VALUES
    ('Sanitation Department',      'waste',       'sanitation@city.gov',   '1800-001-0001', 'Mr. Ramesh Kumar'),
    ('Public Works Department',    'road',        'pwd@city.gov',          '1800-001-0002', 'Mr. Suresh Patel'),
    ('Water Supply Department',    'water',       'water@city.gov',        '1800-001-0003', 'Ms. Priya Sharma'),
    ('Drainage & Sewage Dept',     'drainage',    'drainage@city.gov',     '1800-001-0004', 'Mr. Ajay Singh'),
    ('Electricity Department',     'streetlight', 'electricity@city.gov',  '1800-001-0005', 'Mr. Vikram Nair');

-- ── Seed Admin ────────────────────────────────────────────────────────────
-- Password is: admin123  (hashed below — the app will handle this)
INSERT OR IGNORE INTO admins (name, email, password, role) VALUES
    ('Super Admin', 'admin@urbansense.com', 'WILL_BE_SET_BY_APP', 'superadmin');
