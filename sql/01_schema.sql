-- Onlayn mağaza bazası. Yalnız PRIMARY KEY indeksləri yaradılır:
-- PostgreSQL xarici açarlar (FOREIGN KEY) üçün avtomatik indeks YARATMIR.
DROP TABLE IF EXISTS orders, products, customers CASCADE;

CREATE TABLE customers (
    customer_id  integer PRIMARY KEY,
    full_name    text NOT NULL,
    email        text NOT NULL,
    city         text NOT NULL,
    created_at   date NOT NULL
);

CREATE TABLE products (
    product_id   integer PRIMARY KEY,
    name         text NOT NULL,
    category     text NOT NULL,
    price        numeric(10,2) NOT NULL CHECK (price > 0)
);

CREATE TABLE orders (
    order_id       integer PRIMARY KEY,
    customer_id    integer NOT NULL REFERENCES customers,
    product_id     integer NOT NULL REFERENCES products,
    order_date     timestamp NOT NULL,
    quantity       integer NOT NULL,
    total_amount   numeric(12,2),          -- bəzi sətirlərdə NULL (qəsdən)
    status         text NOT NULL,
    payment_method text                    -- fərqli yazılışlar (qəsdən)
);
