-- Expense Tracker database schema
-- Import this file in phpMyAdmin (XAMPP): Import tab -> choose file -> Go.

CREATE DATABASE IF NOT EXISTS expense_tracker
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE expense_tracker;

-- ---------------------------------------------------------------
-- Users and settings
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  name          VARCHAR(100) NOT NULL,
  email         VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_settings (
  user_id           INT PRIMARY KEY,
  currency          VARCHAR(3) NOT NULL DEFAULT 'GBP',
  theme             VARCHAR(10) NOT NULL DEFAULT 'light',
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------
-- Categories (each user owns their own copy of the defaults)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS default_categories (
  id    INT AUTO_INCREMENT PRIMARY KEY,
  name  VARCHAR(60) NOT NULL,
  type  ENUM('income','expense') NOT NULL,
  icon  VARCHAR(40) NOT NULL,
  color VARCHAR(7)  NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS categories (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  name       VARCHAR(60) NOT NULL,
  type       ENUM('income','expense') NOT NULL,
  icon       VARCHAR(40) NOT NULL DEFAULT 'tag',
  color      VARCHAR(7)  NOT NULL DEFAULT '#6c757d',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_cat (user_id, name, type),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------
-- Transactions
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transactions (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  user_id          INT NOT NULL,
  category_id      INT NOT NULL,
  type             ENUM('income','expense') NOT NULL,
  amount           DECIMAL(12,2) NOT NULL,
  description      VARCHAR(255) NOT NULL DEFAULT '',
  transaction_date DATE NOT NULL,
  payment_method   VARCHAR(30) NOT NULL DEFAULT 'Other',
  created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_tx_user_date (user_id, transaction_date),
  INDEX idx_tx_user_cat (user_id, category_id),
  FOREIGN KEY (user_id)      REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (category_id)  REFERENCES categories(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------
-- Notifications
-- dedupe_key stops the same warning being created twice
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  type       VARCHAR(30) NOT NULL,
  title      VARCHAR(120) NOT NULL,
  message    VARCHAR(255) NOT NULL,
  dedupe_key VARCHAR(120) NULL,
  is_read    TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_notif (user_id, dedupe_key),
  INDEX idx_notif_user (user_id, is_read),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------
-- Default categories (copied to each new user at registration)
-- ---------------------------------------------------------------
INSERT INTO default_categories (name, type, icon, color) VALUES
  ('Salary',        'income',  'briefcase',    '#198754'),
  ('Freelance',     'income',  'cash-coin',    '#20c997'),
  ('Investments',   'income',  'graph-up-arrow','#0dcaf0'),
  ('Gifts',         'income',  'gift',         '#6f42c1'),
  ('Other Income',  'income',  'wallet2',      '#6c757d'),
  ('Groceries',     'expense', 'cart',         '#fd7e14'),
  ('Rent',          'expense', 'house',        '#dc3545'),
  ('Transport',     'expense', 'car-front',    '#0d6efd'),
  ('Eating Out',    'expense', 'cup-hot',      '#d63384'),
  ('Utilities',     'expense', 'lightning',    '#ffc107'),
  ('Health',        'expense', 'heart-pulse',  '#198754'),
  ('Entertainment', 'expense', 'film',         '#6f42c1'),
  ('Shopping',      'expense', 'bag',          '#e83e8c'),
  ('Education',     'expense', 'book',         '#0dcaf0'),
  ('Travel',        'expense', 'airplane',     '#20c997'),
  ('Other Expense', 'expense', 'tag',          '#6c757d');
