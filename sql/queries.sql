-- name: Q1 | Bir müştərinin sifarişləri
SELECT order_id, order_date, total_amount, status
FROM orders
WHERE customer_id = 12345
ORDER BY order_id;

-- name: Q2 | 3 günlük dövriyyə
SELECT count(*) AS orders, sum(total_amount) AS revenue
FROM orders
WHERE order_date >= '2025-03-10' AND order_date < '2025-03-13';

-- name: Q3 | Bir ayda qaytarılan sifarişlər
SELECT product_id, count(*) AS returned
FROM orders
WHERE status = 'returned'
  AND order_date >= '2025-05-01' AND order_date < '2025-06-01'
GROUP BY product_id
ORDER BY returned DESC, product_id
LIMIT 20;

-- name: Q4 | Ən böyük 10 sifariş
SELECT order_id, customer_id, total_amount
FROM orders
ORDER BY total_amount DESC NULLS LAST, order_id
LIMIT 10;

-- name: Q5 | E-poçta görə sifarişlər (JOIN)
SELECT o.order_id, p.name, o.total_amount
FROM customers c
JOIN orders o   ON o.customer_id = c.customer_id
JOIN products p ON p.product_id = o.product_id
WHERE lower(c.email) = 'user12345@example.com'
ORDER BY o.order_id;

-- name: Q6 | Çatdırılmış bütün sifarişlər (~70%)
SELECT count(*) AS orders, avg(total_amount) AS avg_amount
FROM orders
WHERE status = 'delivered';
