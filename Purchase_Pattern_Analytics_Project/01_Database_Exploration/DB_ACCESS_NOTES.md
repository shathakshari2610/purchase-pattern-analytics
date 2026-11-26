# Database access notes

What the project brief gives: the database host and a username.
What it does NOT give: the port, the schema (database) name, and the table that holds the Transaction dataset.

I did not guess these. The analysis in this project uses the CSV exported from MySQL Workbench
(`transaction_data_raw.csv`). To repeat the export yourself, use `export_from_mysql.py`
(it reads the connection details from environment variables).

Security: the Word brief contains a database password in plain text. It is not copied into any file in this project.
Ask the provider to change that password, and never upload it to GitHub.
