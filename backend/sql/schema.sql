-- Schema for product_db.
-- Run from backend/ with:
--   mysql -u root -p product_db < sql/schema.sql
-- Safe to run more than once: IF NOT EXISTS skips tables that already exist.

CREATE TABLE IF NOT EXISTS products (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    name        VARCHAR(255)  NOT NULL,
    description TEXT          NULL,
    price       DECIMAL(10,2) NOT NULL,
    status      ENUM('active', 'inactive') NOT NULL DEFAULT 'active',

    PRIMARY KEY (id),
    CONSTRAINT chk_products_price_non_negative CHECK (price >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS users (
    id              INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    email           VARCHAR(255)  NOT NULL,
    hashed_password VARCHAR(255)  NOT NULL,  -- Argon2 hash, the plain password is never stored
    role            ENUM('admin', 'customer') NOT NULL DEFAULT 'customer',
    is_active       BOOLEAN       NOT NULL DEFAULT TRUE,  -- FALSE locks the user out immediately
    created_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
