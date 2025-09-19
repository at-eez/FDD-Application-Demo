from get_data import InfluxDBManager, get_dataframe_from_influx, get_all_equipment_list
import pandas as pd
from loguru import logger

def generate_data_availability_report(equip_type, equipment, df, point_names, output_file='data_availability_report.csv'):
    """
    Generate a CSV report in long format showing data availability for point names mentioned in FDD rules.
    
    Args:
        equip_type (str): Equipment type
        equipment (str): Equipment name
        df (pandas.DataFrame): Input dataframe with time series data
        point_names (list): List of point names from FDD rules
        output_file (str): Output CSV file name
        
    Returns:
        dict: Dictionary with availability info for the current equipment
    """
    try:
        import os
        
        # Create list to store long format data
        long_format_data = []
        availability_info = {
            'equip_type': equip_type,
            'equipment': equipment
        }
        
        # Get start and end time from dataframe
        if not df.empty:
            start_time = df.index.min().strftime('%Y-%m-%d %H:%M:%S')
            end_time = df.index.max().strftime('%Y-%m-%d %H:%M:%S')
        else:
            start_time = None
            end_time = None
        
        # Check each point name and create row for each
        for point_name in point_names:
            if point_name in df.columns:
                # Count non-null values
                non_null_count = df[point_name].notna().sum()
                availability_info[point_name] = non_null_count
                
                # Get last valid value
                last_value = None
                if non_null_count > 0:
                    last_valid_series = df[point_name].dropna()
                    if not last_valid_series.empty:
                        last_value = last_valid_series.iloc[-1]
                        # Convert to float if possible for consistency
                        try:
                            last_value = float(last_value)
                        except (ValueError, TypeError):
                            pass  # Keep original value if not convertible
                
                # Create row for this point
                row = {
                    'equip_type': equip_type,
                    'equipment': equipment,
                    'point_name': point_name,
                    'start_time': start_time,
                    'end_time': end_time,
                    'last_value': last_value,
                    'count': non_null_count
                }
            else:
                # Point name is missing
                availability_info[point_name] = -1
                
                # Create row for missing point
                row = {
                    'equip_type': equip_type,
                    'equipment': equipment,
                    'point_name': point_name,
                    'start_time': start_time,
                    'end_time': end_time,
                    'last_value': None,
                    'count': -1
                }
            
            long_format_data.append(row)
        
        # Create DataFrame for this equipment's data
        new_equipment_df = pd.DataFrame(long_format_data)
        
        # Check if CSV file exists
        file_exists = os.path.exists(output_file)
        
        if file_exists:
            # Read existing data and append/update
            try:
                existing_df = pd.read_csv(output_file)
                
                # Remove existing rows for this equipment to avoid duplicates
                mask = (existing_df['equip_type'] == equip_type) & (existing_df['equipment'] == equipment)
                existing_df = existing_df[~mask]
                
                # Append new data
                updated_df = pd.concat([existing_df, new_equipment_df], ignore_index=True)
                
            except Exception as e:
                logger.warning(f"Error reading existing CSV: {e}. Creating new file.")
                updated_df = new_equipment_df
        else:
            updated_df = new_equipment_df
        
        # Ensure columns are in the right order
        column_order = ['equip_type', 'equipment', 'point_name', 'start_time', 'end_time', 'last_value', 'count']
        updated_df = updated_df[column_order]
        
        # Save to CSV
        updated_df.to_csv(output_file, index=False)
        logger.info(f"Data availability report updated: {output_file}")
        
        return availability_info
        
    except Exception as e:
        logger.error(f"Error generating data availability report: {str(e)}")
        return {}



def check_data_quality(start_date, end_date, equipment_list=None, interval='15m', fn='last'):
    """
    Check data quality for all equipment in the database.
    
    Args:
        start_date (str or pendulum.DateTime): Start date in Hong Kong time
        end_date (str or pendulum.DateTime): End date in Hong Kong time
        equipment_list (list): Optional list of (equip_type, equipment) tuples. If None, will fetch all equipment
        interval (str): Time interval for data aggregation (default: '15m')
        fn (str): Aggregation function to use (default: 'last')
        
    Returns:
        pandas.DataFrame: DataFrame with columns: point_name, equipment, equip_type, start_time, end_time, count, std
    """
    logger.info("Starting data quality check...")
    
    quality_results = []
    
    with InfluxDBManager() as db_manager:
        # Get equipment list if not provided
        if equipment_list is None:
            logger.info("Fetching equipment list...")
            equipment_list = get_all_equipment_list(db_manager, start_date, end_date)
            
        if not equipment_list:
            logger.warning("No equipment found to check")
            return pd.DataFrame()
            
        logger.info(f"Checking data quality for {len(equipment_list)} equipment entries...")
        
        # Process each equipment
        for i, (equip_type, equipment) in enumerate(equipment_list, 1):
            try:
                logger.info(f"Processing {i}/{len(equipment_list)}: {equip_type} - {equipment}")
                
                # Get data for this equipment
                df = get_dataframe_from_influx(
                    start_date=start_date,
                    end_date=end_date,
                    equip_type=equip_type,
                    equipment=equipment,
                    interval=interval,
                    fn=fn,
                    client_manager=db_manager
                )
                
                if df.empty:
                    logger.warning(f"No data found for {equip_type} - {equipment}")
                    continue
                    
                # Calculate statistics for each point (column)
                for point_name in df.columns:
                    point_data = df[point_name].dropna()
                    
                    if len(point_data) == 0:
                        continue
                        
                    # Calculate statistics
                    start_time = point_data.index.min()
                    end_time = point_data.index.max()
                    count = len(point_data)
                    std = point_data.std()
                    
                    quality_results.append({
                        'point_name': point_name,
                        'equipment': equipment,
                        'equip_type': equip_type,
                        'start_time': start_time,
                        'end_time': end_time,
                        'count': count,
                        'std': std
                    })
                    
            except Exception as e:
                logger.error(f"Error processing {equip_type} - {equipment}: {str(e)}")
                continue
    
    # Create results DataFrame
    if quality_results:
        result_df = pd.DataFrame(quality_results)
        result_df = result_df.sort_values(['equip_type', 'equipment', 'point_name'])
        logger.info(f"Data quality check completed. Found {len(result_df)} data points.")
        return result_df
    else:
        logger.warning("No data quality results generated")
        return pd.DataFrame()
    

if __name__ == "__main__":
    test_start_date = "2025-08-26"
    test_end_date = "2025-08-30"
    print("\n=== Testing data quality check ===")
    quality_df = check_data_quality(
        start_date=test_start_date,
        end_date=test_end_date
    )
    
    if not quality_df.empty:
        print(f"Quality check results shape: {quality_df.shape}")
        print("\nFirst few rows:")
        print(quality_df.head())
        quality_df.to_csv('data_quality_report.csv', index=False)
        
    else:
        print("No data found for quality check")
