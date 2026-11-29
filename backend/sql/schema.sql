-- Schema for product_db.
-- Run from the project root with:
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
