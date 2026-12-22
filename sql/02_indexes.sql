-- Q1, Q5: müştəriyə görə axtarış və JOIN
CREATE INDEX idx_orders_customer ON orders (customer_id);

-- Q2: tarix aralığı. INCLUDE sayəsində cədvələ müraciət lazım olmur (Index Only Scan)
CREATE INDEX idx_orders_date ON orders (order_date) INCLUDE (total_amount);

-- Q3: kompozit örtücü indeks. Əvvəl bərabərlik (=) sütunu, sonra aralıq sütunu.
-- INCLUDE olmadan planlayıcı bu indeksi seçmirdi (cədvələ çoxlu təsadüfi müraciət lazım idi)
CREATE INDEX idx_orders_status_date ON orders (status, order_date) INCLUDE (product_id);

-- Q4: ORDER BY ... DESC LIMIT üçün hazır sıralanmış indeks
CREATE INDEX idx_orders_amount ON orders (total_amount DESC NULLS LAST, order_id);

-- Q5: lower(email) ifadəsi üzrə indeks. Adi (email) indeksi burada işləməzdi
CREATE INDEX idx_customers_email_lower ON customers (lower(email));
