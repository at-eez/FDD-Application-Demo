# import pandas as pd
# import sqlite3

# # Load Excel data
# df = pd.read_excel('FDD_Library_ES_modified.xlsx')

# # Connect to SQLite DB
# conn = sqlite3.connect('jedi_fdd.db')
# cursor = conn.cursor()

# #Insert data into jedi_rule
# for _, row in df.iterrows():
#     cursor.execute('''
#         INSERT INTO jedi_rule (
#             jru_id, jru_jet_name, jru_rule, jru_desc, jru_jeq_name, jru_severity,
#             jru_name, jru_topic, jru_action
#         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
#     ''', (
#         row['rule_id'],
#         row['equip_type'],
#         row['rule_expr'],
#         row['desc'],
#         row['target'],
#         row['severity'],
#         row['title'],
#         row['topic'],
#         row['recommended_actions']
#     ))

# conn.commit()
# conn.close()



import pickle
import sqlite3

# Load pickle data
with open('fdd_test_results.pkl', 'rb') as f:
    fault_data = pickle.load(f)

conn = sqlite3.connect('jedi_fdd.db')
cursor = conn.cursor()

for rule_id, details in fault_data.items():
    for start_time, end_time in details['true_ranges']:
        if details['total_violations'] > 0:
            cursor.execute('''
                INSERT INTO jedi_fault (
                    jfa_jru_id, start_time, end_time
                ) VALUES (?, ?, ?)
            ''', (int(rule_id), start_time, end_time))

conn.commit()
conn.close()
