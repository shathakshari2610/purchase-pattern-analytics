# Data dictionary

| Column | Type | Meaning | Notes found during exploration |
|---|---|---|---|
| BillNo | text | Invoice number. One bill is one shopping basket. | Letters in a bill number mark accounting adjustments. |
| Itemname | text | Product description | Names are cut at 35 characters. 1,443 rows are empty. The same product is sometimes written with extra spaces. |
| Quantity | number | Units bought on that line | Negative values are returns or write-offs. |
| Present_Date | datetime (dd-mm-yyyy hh:mm) | Date and time of the bill | 1 Dec 2010 to 9 Dec 2011. December 2011 is only a partial month. |
| Price | number | Unit price | Zero or negative prices are adjustments. |
| CustomerID | number | Customer identifier | Missing on about 26% of rows. |
| Country | text | Customer country | "RSA" and "USA" are abbreviations; "Unspecified" exists. |

One row = one product line on one bill.
