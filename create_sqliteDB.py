import sqlite3

# Connect to (or create) the database file
conn = sqlite3.connect('jedi_fdd.db')
cursor = conn.cursor()

# Create jedi_rule table
cursor.execute('''
CREATE TABLE IF NOT EXISTS jedi_rule (
    jru_id INTEGER PRIMARY KEY AUTOINCREMENT,
    jru_jet_name VARCHAR,
    jru_rule VARCHAR,
    jru_desc VARCHAR,
    jru_jeq_name VARCHAR,
    jru_severity VARCHAR,
    jru_name VARCHAR,
    jru_topic VARCHAR,
    jru_action VARCHAR,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    modified DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

# Create jedi_fault table
cursor.execute('''
CREATE TABLE IF NOT EXISTS jedi_fault (
    jfa_id INTEGER PRIMARY KEY AUTOINCREMENT,
    jfa_jru_id INTEGER,
    start_time DATETIME,
    end_time DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    modified DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (jfa_jru_id) REFERENCES jedi_rule(jru_id)
)
''')

# Commit and close
conn.commit()
conn.close()
