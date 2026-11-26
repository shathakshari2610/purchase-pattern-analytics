# CDACL-005: Purchase Pattern Analytics

Market basket analysis of retail transactions with the Apriori algorithm (DataMites Certified Data Analyst client project).

**Question:** which products do customers buy together, and how can the business use it?

## Headline results (UK bills, minimum support 2%)
See `10_Evidence/pipeline_results.json` for every number. In short: 520,805 raw lines -> 510,809 after cleaning (1.92% removed); 17,849 UK bills mined; 401 frequent itemsets (301 single, 95 pairs, 5 triples); 220 rules with lift above 1, 75 of them strong (confidence >= 50%, lift >= 3). The strongest rules link variants of the same product line (Regency teacups, Charlotte bags, jumbo bags, wooden Christmas decorations).

## Folders
| Folder | What is inside |
|---|---|
| 01_Database_Exploration | raw CSV, MySQL export script, data dictionary, dataset overview, database access notes |
| 02_Data_Cleaning | cleaning script and notebook, cleaning log, cleaned dataset, basket matrix |
| 03_EDA_Analysis | EDA script and notebook, statistics, missing value and outlier tables |
| 04_Apriori_Algorithm | Apriori (written from scratch), frequent itemsets, association rules, sensitivity table |
| 05_Visualizations | all charts (eda, trends, apriori) |
| 06_Streamlit_Dashboard | interactive dashboard |
| 07_Business_Insights | findings and recommendations |
| 08_Project_Report | kick-off and domain analysis, initial EDA report, insights report, final documentation (Word) |
| 09_Presentation | stakeholder slides |
| 10_Evidence | run log, results, requirements checklist, screenshot guide |

## Run it
```bash
pip install -r requirements.txt
python 02_Data_Cleaning/data_cleaning.py
python 03_EDA_Analysis/eda.py
python 04_Apriori_Algorithm/apriori_analysis.py
streamlit run 06_Streamlit_Dashboard/app.py
```
The three scripts are also available as notebooks (.ipynb) in their folders. Run them from inside their own folder.

## Notes
- The database host and username in the brief are not enough to connect (port, schema and table are missing), so the analysis uses the exported CSV.
- No credentials are stored in this repository.
