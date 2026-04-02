from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
import pandas as pd
import threading
import time
import logging
from sqlalchemy import create_engine
import pymysql
import pyodbc

# Initialize Flask and set up logging
app = Flask(__name__)

### 172.16.0.7 ###
# Setup Flask SQLAlchemy connection URIs (for both MySQL and MSSQL)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Le0p@nline2007@172.16.0.17:3306/ai'
app.config['SQLALCHEMY_BINDS'] = {
    'mssql': 'mssql+pyodbc://sa:Lc$B!@2025*#@144.48.0.61/ai?driver=ODBC+Driver+17+for+SQL+Server'
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_POOL_SIZE'] = 10
app.config['SQLALCHEMY_POOL_RECYCLE'] = 280

db = SQLAlchemy(app)

# Configure logging
logging.basicConfig(level=logging.INFO, filename='app.log', filemode='a', format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)




def fetch_data_from_mysql():
    """Fetch data from MySQL database using SQLAlchemy and Pandas"""
    mysql_engine = None
    try:
        print("Starting DB connection...")
        uri = app.config.get('SQLALCHEMY_DATABASE_URI')
        print(f"Using URI: {uri}")
        if not uri:
            raise ValueError("SQLALCHEMY_DATABASE_URI is not set in app config.")
        
        mysql_engine = create_engine(uri)
        ## query = '''SELECT * FROM ai.incoming_booking_ai_8 LIMIT 1''' ##
        query = '''Select * from oms_leopards_online.dispatch_gatepass limit 1 '''
        print('query is extracted')
        print(query)
        df = pd.read_sql(query, mysql_engine)
        print(df)
        print(f"Fetched {len(df)} rows from MySQL.")
        return df
    except Exception as e:
        logger.exception("Error fetching data from MySQL")  # includes traceback
        return None
    finally:
        if mysql_engine:
            mysql_engine.dispose()





def transform_data(df):
    """Transform the fetched data using Pandas"""
    try:
        df_transformed = df.rename(columns={"old_col": "new_col"})
        logger.info("Data transformation complete.")
        return df_transformed
    except Exception as e:
        logger.error(f"Error during data transformation: {e}")
        return None

def load_to_mssql(df, chunk_size=1000):
    """Load data into MS-SQL Server in chunks with multi-threading"""
    try:
        mssql_engine = create_engine(app.config['SQLALCHEMY_BINDS']['mssql'])
        
        def insert_chunk(chunk):
            try:
                chunk.to_sql('Test_table', con=mssql_engine, if_exists='append', index=False)
                logger.info(f"Inserted {len(chunk)} rows into MS-SQL Server.")
            except Exception as e:
                logger.error(f"Error inserting chunk into MS-SQL Server: {e}")
        
        threads = []
        for start in range(0, len(df), chunk_size):
            chunk = df.iloc[start:start+chunk_size]
            thread = threading.Thread(target=insert_chunk, args=(chunk,))
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()

    except Exception as e:
        logger.error(f"Error loading data into MS-SQL Server: {e}")

@app.route('/process_data', methods=['GET'])
def process_data():
    start_time = time.time()

    df = fetch_data_from_mysql()
    if df is None:
        return jsonify({"error": "Failed to fetch data from MySQL"}), 500

    transformed_data = transform_data(df)
    if transformed_data is None:
        return jsonify({"error": "Failed to transform data"}), 500

    load_start_time = time.time()
    load_to_mssql(transformed_data)
    load_end_time = time.time()
    
    end_time = time.time()
    total_time = round(end_time - start_time, 2)
    load_time = round(load_end_time - load_start_time, 2)

    return jsonify({
        "message": "Data processing completed successfully.",
        "total_time": total_time,
        "data_loading_time": load_time
    })

@app.route('/hello', methods = ['GET'])
def run():
    return 'Hello from haseeb'

if __name__ == '__main__':
    app.run(debug=True)
