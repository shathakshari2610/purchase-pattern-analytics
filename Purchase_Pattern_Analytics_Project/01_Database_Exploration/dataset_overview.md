# Raw dataset overview (transaction_data_raw.csv)

- Rows: 520,805
- Columns: 7 (BillNo, Itemname, Quantity, Present_Date, Price, CustomerID, Country)
- Unique bills: 21,593
- Unique products: 4,186
- Unique customers: 4,289
- Countries: 30
- Date range: 2010-12-01 08:26:00 to 2011-12-09 12:50:00

## First 5 rows

|   BillNo | Itemname                            |   Quantity | Present_Date     |   Price |   CustomerID | Country        |
|---------:|:------------------------------------|-----------:|:-----------------|--------:|-------------:|:---------------|
|   536365 | WHITE HANGING HEART T-LIGHT HOLDER  |          6 | 01-12-2010 08:26 |    2.55 |        17850 | United Kingdom |
|   536365 | WHITE METAL LANTERN                 |          6 | 01-12-2010 08:26 |    3.39 |        17850 | United Kingdom |
|   536365 | CREAM CUPID HEARTS COAT HANGER      |          8 | 01-12-2010 08:26 |    2.75 |        17850 | United Kingdom |
|   536365 | KNITTED UNION FLAG HOT WATER BOTTLE |          6 | 01-12-2010 08:26 |    3.39 |        17850 | United Kingdom |
|   536365 | RED WOOLLY HOTTIE WHITE HEART.      |          6 | 01-12-2010 08:26 |    3.39 |        17850 | United Kingdom |

## Column profile

|              |   non_null |   missing |   unique_values | example_1                          |
|:-------------|-----------:|----------:|----------------:|:-----------------------------------|
| BillNo       |     520805 |         0 |           21593 | 536365                             |
| Itemname     |     519362 |      1443 |            4186 | WHITE HANGING HEART T-LIGHT HOLDER |
| Quantity     |     520804 |         1 |             687 | 6                                  |
| Present_Date |     520803 |         2 |           19578 | 01-12-2010 08:26                   |
| Price        |     520804 |         1 |            1284 | 2.550                              |
| CustomerID   |     387003 |    133802 |            4289 | 17850                              |
| Country      |     520803 |         2 |              30 | United Kingdom                     |