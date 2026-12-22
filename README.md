# SQL verilənlər bazasının optimallaşdırılması

Sərbəst iş, mövzu 9. PostgreSQL-də 500 000 sifarişlik baza üzərində 6 sorğunun icra müddəti indekssiz və indeksli ölçülür, icra planları `EXPLAIN ANALYZE` ilə araşdırılır.

**Əsas nəticə:** indekslər 6 sorğudan 5-ni 48–262 dəfə sürətləndirdi. Cədvəlin təxminən 70%-ni oxuyan Q6-ya isə təsir etmədi. Bunun qarşılığında 10 000 sətrin əlavə edilməsi 1.8 dəfə yavaşladı.

![Sorğuların icra müddəti](results/01_query_times.png)

## Texnologiyalar

PostgreSQL 16, Python 3.13, Pandas, NumPy, Matplotlib, psycopg2, Git.

## İşə salma

PostgreSQL-də istifadəçi və baza yaradın (`psql -U postgres` daxilində):

```sql
CREATE ROLE shop LOGIN PASSWORD 'shop';
CREATE DATABASE shop_db OWNER shop;
```

Kitabxanaları quraşdırın, `.env.example` faylını `.env` adı ilə kopyalayın və layihəni işə salın:

```bash
pip install -r requirements.txt
python main.py
```

`main.py` hər dəfə `shop_db` bazasındakı `customers`, `products`, `orders` cədvəllərini silib yenidən yaradır.

## Layihənin quruluşu

| Fayl | Vəzifəsi | Tapşırıq |
|---|---|---|
| `sql/01_schema.sql` | Cədvəllərin yaradılması | 1 |
| `src/generate_data.py` | Sintetik məlumatın yaradılması və `COPY` ilə yüklənməsi | 1 |
| `src/analyze_data.py` | Pandas ilə təmizləmə, NumPy ilə statistika | 2, 3 |
| `sql/queries.sql` | Ölçülən 6 sorğu | 4 |
| `sql/02_indexes.sql`, `sql/03_drop_indexes.sql` | İndekslərin yaradılması və silinməsi | 5 |
| `src/benchmark.py` | Ölçmə və `EXPLAIN ANALYZE` | 4, 5, 6 |
| `src/visualize.py` | Təhlil və qrafiklər | 7 |
| `results/` | CSV cədvəllər, qrafiklər, icra planları | 6, 7 |

## 1. Verilənlər bazası

Onlayn mağaza modeli: `customers` (50 000), `products` (1 000), `orders` (500 000 sətir, 2023–2025). Məlumat sintetikdir və sabit `seed` ilə yaradılır, ona görə hər icrada eynidir. Təmizləmə mərhələsi mənalı olsun deyə məlumata qəsdən təkrarlar, boş qiymətlər və fərqli yazılışlar əlavə edilib.

## 2. Pandas ilə ilkin emal

| Addım | Sətir sayı |
|---|---:|
| Oxunan sətirlər | 500 000 |
| Silinən təkrar sifarişlər | 997 |
| Bərpa edilən boş məbləğ (qiymət × say) | 5 002 |
| Düzəldilən ödəniş üsulu yazılışı (` CARD` → `card`) | 15 110 |
| `unknown` ilə əvəz edilən boş ödəniş üsulu | 2 543 |
| Təmiz sətirlər | 499 003 |

Təmizləmə yalnız Pandas-dakı surətdə aparılır, bazadakı cədvəl dəyişmir. Sorğular 500 000 sətirlik ilkin cədvəldə ölçülür.

## 3. NumPy ilə statistika

| Göstərici | Sifariş məbləği, AZN |
|---|---:|
| Orta | 260.36 |
| Median | 108.38 |
| Standart kənarlaşma | 420.44 |
| Q1 / Q3 | 48.48 / 287.24 |
| 95-ci persentil | 1 032.78 |
| Asimmetriya | 4.10 |

Orta qiymət mediandan 2.4 dəfə böyükdür: az sayda bahalı elektronika sifarişi ortanı yuxarı çəkir. Paylanma sağa asimmetrikdir, ona görə tipik sifarişi median daha yaxşı təsvir edir.

![Məlumatların icmalı](results/04_data_overview.png)

## 4–5. İndekssiz və indeksli icra

**Ölçmə üsulu.** Hər sorğu 5 dəfə "isinmə" üçün, sonra 50 dəfə ölçülərək icra olunur. Müddət Python tərəfində, nəticənin alınması daxil olmaqla götürülür. Hər iki mərhələdən əvvəl `VACUUM ANALYZE` çalışdırılır ki, fərq yalnız indekslərdən yaransın. Müqayisə median üzrə aparılır, çünki o, təsadüfi gecikmələrə az həssasdır. Proqram həmçinin yoxlayır ki, sorğuların nəticəsi hər iki mərhələdə eynidir.

| Sorğu | İndekssiz, ms | İndeksli, ms | Sürətlənmə |
|---|---:|---:|---:|
| Q1. Bir müştərinin sifarişləri | 10.53 | 0.10 | 107× |
| Q2. 3 günlük dövriyyə | 10.63 | 0.22 | 48× |
| Q3. Bir ayda qaytarılan sifarişlər | 11.90 | 0.21 | 56× |
| Q4. Ən böyük 10 sifariş | 21.44 | 0.08 | 262× |
| Q5. E-poçta görə sifarişlər (JOIN) | 22.03 | 0.20 | 109× |
| Q6. Çatdırılmış bütün sifarişlər | 17.79 | 17.27 | 1.0× |

Q6-dakı kiçik fərq ölçmə səhvidir: hər iki halda icra planı eynidir.

![İcraların sabitliyi](results/02_run_stability.png)

## 6. EXPLAIN ANALYZE

Buffer PostgreSQL-in oxuduğu 8 KB-lıq səhifədir. Tam planlar `results/plans/` qovluğundadır.

| Sorğu | Əvvəl | Sonra | Buffer (əvvəl → sonra) |
|---|---|---|---:|
| Q1 | Parallel Seq Scan | Bitmap Index Scan + Bitmap Heap Scan | 5195 → 11 |
| Q2 | Parallel Seq Scan | Index Only Scan | 5083 → 9 |
| Q3 | Parallel Seq Scan | Index Only Scan | 5195 → 6 |
| Q4 | Parallel Seq Scan + Sort | Index Scan (sıralama lazım deyil) | 5209 → 13 |
| Q5 | Seq Scan + Hash Join | Index Scan + Nested Loop | 6815 → 39 |
| Q6 | Parallel Seq Scan | Parallel Seq Scan | 5083 → 5083 |

- **Q1.** İndekssiz halda bir müştərinin 8 sifarişi üçün bütün cədvəl oxunur. PostgreSQL `FOREIGN KEY` sütununa avtomatik indeks yaratmır, onu özümüz yaratmalıyıq.
- **Q2.** `INCLUDE (total_amount)` sayəsində lazımi hər şey indeksin içindədir, cədvələ müraciət olunmur (`Heap Fetches: 0`).
- **Q3.** Adi `(status, order_date)` indeksini planlayıcı seçmədi və yalnız tarix indeksindən istifadə etdi (sınaq icrasında 201 buffer, təxminən 1.5 ms). `INCLUDE (product_id)` əlavə edildikdən sonra 6 buffer kifayət etdi.
- **Q4.** İndeks artıq sıralanmış olduğu üçün ilk 10 yazı birbaşa götürülür.
- **Q5.** Sorğuda `lower(email)` yazıldığı üçün indeks də `lower(email)` ifadəsi üzrə qurulub. Adi `email` indeksi burada işləməzdi.
- **Q6.** Şərtə cədvəlin təxminən 70%-i uyğun gəlir. Bu qədər sətri indekslə tapmaq cədvəli başdan-başa oxumaqdan baha başa gəlir, planlayıcı düzgün olaraq indeksdən istifadə etmir.

## 7. İndekslərin qiyməti

![İndekslərin qiyməti](results/03_index_cost.png)

- 10 000 sətrin `INSERT` müddəti 84 ms-dən 155 ms-ə qalxdı, çünki hər yeni sətir bütün indekslərə də yazılır.
- Yeni indekslər birlikdə 76 MB yer tutur, `orders` cədvəlinin özü isə 40 MB-dır.

## Nəticələr

1. İndeks az sayda sətir seçən sorğularda ən çox fayda verir.
2. Böyük hissəni oxuyan sorğularda (Q6) indeks kömək etmir.
3. İndeks konkret sorğuya uyğun qurulmalıdır: sütunların sırası, `INCLUDE` və ifadə indeksləri nəticəni dəyişir.
4. Hər indeks yazmanı yavaşladır və yer tutur, ona görə yalnız istifadə olunan indekslər saxlanmalıdır.

**Məhdudiyyətlər.** Məlumat sintetikdir və tam yaddaşa sığır, bütün səhifələr keşdən oxunur. Diskdən oxunan daha böyük bazada rəqəmlər fərqli olar. Mütləq müddətlər kompüterdən asılıdır: layihəni yenidən işə saldıqda `results/` yenilənir, bu sənəddəki rəqəmlər isə yox.
