DROP TABLE IF EXISTS account_deletion_requests;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS loans;
DROP TABLE IF EXISTS applications;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  role TEXT NOT NULL DEFAULT 'client' CHECK (role IN ('client', 'admin')),
  first_name TEXT NOT NULL,
  last_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  employment_status TEXT NOT NULL DEFAULT '',
  employer TEXT NOT NULL DEFAULT '',
  monthly_income REAL NOT NULL DEFAULT 0,
  payment_status TEXT NOT NULL DEFAULT 'up_to_date' CHECK (payment_status IN ('up_to_date', 'late')),
  customer_since TEXT NOT NULL DEFAULT (date('now')),
  is_deleted INTEGER NOT NULL DEFAULT 0 CHECK (is_deleted IN (0, 1))
);

CREATE TABLE account_deletion_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Approved', 'Rejected')),
  created_at TEXT NOT NULL,
  reviewed_at TEXT,
  reviewed_by INTEGER REFERENCES users (id) ON DELETE SET NULL,
  admin_note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE applications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  amount REAL NOT NULL CHECK (amount > 0),
  term_months INTEGER NOT NULL CHECK (term_months > 0),
  purpose TEXT NOT NULL,
  rate REAL NOT NULL,
  employment_status TEXT NOT NULL DEFAULT '',
  employer TEXT NOT NULL DEFAULT '',
  monthly_income REAL NOT NULL DEFAULT 0,
  existing_debt REAL NOT NULL DEFAULT 0,
  monthly_expenses REAL NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Approved', 'Rejected')),
  note TEXT NOT NULL DEFAULT '',
  submitted_at TEXT NOT NULL,
  decided_at TEXT,
  decided_by INTEGER REFERENCES users (id)
);

CREATE TABLE loans (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  lender TEXT NOT NULL,
  amount REAL NOT NULL,
  rate REAL NOT NULL,
  term_months INTEGER NOT NULL,
  balance REAL NOT NULL DEFAULT 0,
  status TEXT NOT NULL CHECK (status IN ('Active', 'Approved', 'Paid off', 'Rejected')),
  application_id INTEGER UNIQUE REFERENCES applications (id)
);

CREATE TABLE transactions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
  description TEXT NOT NULL,
  category TEXT NOT NULL,
  amount REAL NOT NULL CHECK (amount > 0),
  date TEXT NOT NULL
);

CREATE INDEX idx_applications_user ON applications (user_id);
CREATE INDEX idx_applications_status ON applications (status);
CREATE INDEX idx_loans_user ON loans (user_id);
CREATE INDEX idx_transactions_user_date ON transactions (user_id, date);
CREATE INDEX idx_deletion_requests_status_created ON account_deletion_requests (status, created_at);
