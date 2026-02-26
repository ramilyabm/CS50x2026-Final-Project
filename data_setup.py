import sqlite3
import pandas as pd
import os

conn = sqlite3.connect('ai_strategy.db')

data_files = {
    'macro': 'data/macro.csv',
    'roi': 'data/roi.csv',
    'sector': 'data/sector.csv',
    'parameters': 'data/parameters.csv',
    'usecase': 'data/usecase.csv',
    'objections': 'data/objections.csv',
    'internet': 'data/internet.csv'
}

for table_name, file_path in data_files.items():
    if os.path.exists(file_path):
        # Read the CSV
        df = pd.read_csv(file_path)
        # Clean column names
        df.columns = [c.strip().replace(' ', '_').replace('.', '') for c in df.columns]
        # Write to SQL
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        print(f"Table '{table_name}' created successfully.")
    else:
        print(f"Could not find {file_path}")

# Create the saved_vault table for the user state feature
conn.execute("CREATE TABLE IF NOT EXISTS saved_vault (id INTEGER PRIMARY KEY, role TEXT, script TEXT)")

conn.close()
