import os
from influxdb_client import InfluxDBClient
from loguru import logger
import pendulum
import pandas as pd
from dotenv import load_dotenv
import warnings
from influxdb_client.client.warnings import MissingPivotFunction

warnings.simplefilter("ignore", MissingPivotFunction)

load_dotenv()

INFLUX_LOCAL_URI = os.getenv("INFLUX_LOCAL_URI")
INFLUX_LOCAL_ORG = os.getenv("INFLUX_LOCAL_ORG")
INFLUX_LOCAL_BUCKET = os.getenv("INFLUX_LOCAL_BUCKET")
INFLUX_LOCAL_TOKEN = os.getenv("INFLUX_LOCAL_TOKEN")

def get_client():
    """Get InfluxDB client connection"""
    client = InfluxDBClient(url=INFLUX_LOCAL_URI, token=INFLUX_LOCAL_TOKEN, org=INFLUX_LOCAL_ORG)
    bucket = INFLUX_LOCAL_BUCKET
    return client, bucket


class InfluxDBManager:
    """Context manager for InfluxDB client connections"""
    
    def __init__(self):
        self.client = None
        self.bucket = None
        
    def __enter__(self):
        self.client, self.bucket = get_client()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            self.client.close()
            
    def get_query_api(self):
        """Get query API from the managed client"""
        return self.client.query_api()
    
    def get_bucket(self):
        """Get bucket name"""
        return self.bucket


def get_dataframe_from_influx(start_date, end_date, equip_type, equipment, interval='15m', fn='last', client_manager=None):
    """
    Get a DataFrame from InfluxDB with specified parameters.
    
    Args:
        start_date (str or pendulum.DateTime): Start date in Hong Kong time
        end_date (str or pendulum.DateTime): End date in Hong Kong time
        equip_type (str): Equipment type filter (required)
        equipment (str): Equipment name filter (required)
        interval (str): Time interval for data aggregation (default: '15min')
        fn (str): Aggregation function to use (default: 'last')
        client_manager (InfluxDBManager): Optional client manager for reusing connections

    Returns:
        pandas.DataFrame: DataFrame with _field as columns and _value as values, indexed by time in HKT
    """
    try:
        # Validate required parameters
        if not equip_type:
            raise ValueError("equip_type parameter is required and cannot be empty")
        if not equipment:
            raise ValueError("equipment parameter is required and cannot be empty")
            
        # Use provided client manager or create new connection
        if client_manager:
            query_api = client_manager.get_query_api()
            bucket = client_manager.get_bucket()
            close_client = False
        else:
            client, bucket = get_client()
            query_api = client.query_api()
            close_client = True
        
        # Convert input dates to pendulum objects in Hong Kong timezone
        hk_tz = pendulum.timezone('Asia/Hong_Kong')
        
        if isinstance(start_date, str):
            start_dt = pendulum.parse(start_date, tz=hk_tz)
        else:
            start_dt = start_date.in_timezone(hk_tz)
            
        if isinstance(end_date, str):
            end_dt = pendulum.parse(end_date, tz=hk_tz)
        else:
            end_dt = end_date.in_timezone(hk_tz)
            
        # Convert to UTC for InfluxDB query
        start_utc = start_dt.in_timezone('UTC').to_iso8601_string()
        end_utc = end_dt.in_timezone('UTC').to_iso8601_string()
        
        logger.info(f"Querying data from {start_dt.to_iso8601_string()} to {end_dt.to_iso8601_string()} (HKT)")
        logger.info(f"UTC range: {start_utc} to {end_utc}")

        # Build the Flux query with proper syntax
        query = f'''
        from(bucket: "{bucket}")
            |> range(start: {start_utc}, stop: {end_utc})
            |> filter(fn: (r) => r["equip_type"] == "{equip_type}")
            |> filter(fn: (r) => r["equipment"] == "{equipment}")
            |> aggregateWindow(every: {interval}, fn: {fn}, createEmpty: false)
            |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
            |> drop(columns: ["_start", "_stop", "_measurement", "equip_type", "equipment"])
            '''
        
        logger.debug(f"Executing query: {query}")
        
        # Execute query
        df = query_api.query_data_frame(query)
        
        if df.empty:
            logger.warning("No data found for the specified criteria")
            return pd.DataFrame()
            
        # Convert time column to Hong Kong timezone
        if '_time' in df.columns:
            df['_time'] = pd.to_datetime(df['_time']).dt.tz_convert('Asia/Hong_Kong')
            df.set_index('_time', inplace=True)
            
        # Remove metadata columns that might not be needed
        metadata_cols = ['result', 'table', '_measurement']
        df = df.drop(columns=[col for col in metadata_cols if col in df.columns], errors='ignore')
        
        logger.info(f"Retrieved {len(df)} rows with {len(df.columns)} columns")
        logger.info(f"Columns: {list(df.columns)}")
        
        return df
        
    except Exception as e:
        logger.error(f"Error retrieving data from InfluxDB: {str(e)}")
        raise
    finally:
        # Close the client connection only if we created it
        if close_client and 'client' in locals():
            client.close()


def get_all_equipment_list(client_manager=None, start_date=None, end_date=None):
    """
    Get a list of all equipment and their types from the InfluxDB bucket.
    
    Args:
        client_manager (InfluxDBManager): Optional client manager for reusing connections
        start_date (str): Optional start date filter
        end_date (str): Optional end date filter
        
    Returns:
        list: List of tuples (equip_type, equipment)
    """
    try:
        # Use provided client manager or create new connection
        if client_manager:
            query_api = client_manager.get_query_api()
            bucket = client_manager.get_bucket()
            close_client = False
        else:
            client, bucket = get_client()
            query_api = client.query_api()
            close_client = True
            
        # Build query to get unique equipment combinations
        time_filter = ""
        if start_date and end_date:
            hk_tz = pendulum.timezone('Asia/Hong_Kong')
            if isinstance(start_date, str):
                start_dt = pendulum.parse(start_date, tz=hk_tz)
            else:
                start_dt = start_date.in_timezone(hk_tz)
            if isinstance(end_date, str):
                end_dt = pendulum.parse(end_date, tz=hk_tz)
            else:
                end_dt = end_date.in_timezone(hk_tz)
            start_utc = start_dt.in_timezone('UTC').to_iso8601_string()
            end_utc = end_dt.in_timezone('UTC').to_iso8601_string()
            time_filter = f'|> range(start: {start_utc}, stop: {end_utc})'
        else:
            time_filter = '|> range(start: -30d)'  # Default to last 30 days
        
        query = f'''
        from(bucket: "{bucket}")
            {time_filter}
            |> filter(fn: (r) => exists r["equip_type"] and exists r["equipment"])
            |> keep(columns: ["equip_type", "equipment"])
            |> group(columns: ["equip_type", "equipment"])
            |> distinct(column: "equipment")
            |> drop(columns: ["_value"])
        '''
        
        logger.info("Fetching equipment list from InfluxDB...")
        df = query_api.query_data_frame(query)

        # Remove metadata columns that might not be needed
        metadata_cols = ['result', 'table', '_measurement']
        df = df.drop(columns=[col for col in metadata_cols if col in df.columns], errors='ignore')
        
        if df.empty:
            logger.warning("No equipment found in the database")
            return []
            
        # Extract unique equipment combinations
        equipment_list = []
        for _, row in df.iterrows():
            equip_type = row['equip_type']
            equipment = row['equipment']
            if pd.notna(equip_type) and pd.notna(equipment):
                equipment_list.append((equip_type, equipment))
        
        equipment_list = list(set(equipment_list))  # Remove duplicates
        logger.info(f"Found {len(equipment_list)} unique equipment entries")
        
        return equipment_list
        
    except Exception as e:
        logger.error(f"Error fetching equipment list: {str(e)}")
        raise
    finally:
        if close_client and 'client' in locals():
            client.close()



if __name__ == "__main__":
    test_start_date = "2025-08-26"
    test_end_date = "2025-08-30"
    test_equip_type = "CH"
    test_equipment = "WCC_01A"
    
    print("=== Testing functionality ===")
    df = get_dataframe_from_influx(test_start_date, test_end_date, test_equip_type, test_equipment, interval='15m', fn='last')
    print(f"Retrieved data shape: {df.shape}")
    if not df.empty:
        print(f"Columns: {list(df.columns)}")
        print(f"Date range: {df.index.min()} to {df.index.max()}")

