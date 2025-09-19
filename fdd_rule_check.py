from get_data import get_dataframe_from_influx, InfluxDBManager
from data_check import generate_data_availability_report
from db_helper import JediFDDDatabase, convert_fault_periods_to_legacy_format
import pandas as pd
import pickle
import re
from loguru import logger
import sys

# show logs with priority above INFO
logger.remove()
logger.add(sys.stderr, level="WARNING")


def extract_point_names_from_rule(rule_expression):
    """
    Extract point names (column names) from a pandas rule expression.
    
    Args:
        rule_expression (str): The pandas expression containing column references
        
    Returns:
        list: List of unique point names found in the expression
    """
    # Pattern to match df['column_name'] or df['.column_name']
    pattern = r"df\['([^']+)'\]"
    matches = re.findall(pattern, rule_expression)
    
    # Remove duplicates and return
    return list(set(matches))


def general_rule_check(df, rule, equip_type=None, equipment=None, generate_report=True):
    """
    Evaluate a FDD rule against a dataframe and return Boolean series.
    
    Args:
        df (pandas.DataFrame): Input dataframe with time series data
        rule (tuple or dict): Rule containing rule_id and rule_expression
                             Can be (rule_id, rule_expression) tuple or 
                             {'rule_id': id, 'rule_expression': expression} dict
        equip_type (str, optional): Equipment type for reporting
        equipment (str, optional): Equipment name for reporting
        generate_report (bool): Whether to generate data availability report
                             
    Returns:
        pandas.Series: Boolean series indicating rule violations
    """
    try:
        # Handle different rule input formats
        if isinstance(rule, tuple):
            rule_id, rule_expression = rule
        elif isinstance(rule, dict):
            rule_id = rule.get('rule_id')
            rule_expression = rule.get('rule_expression')
        else:
            rule_id = getattr(rule, 'rule_id', 'unknown')
            rule_expression = getattr(rule, 'rule_expression', str(rule))
            
        logger.info(f"Evaluating rule {rule_id}: {rule_expression}")
        
        # Check if dataframe is empty
        if df.empty:
            logger.warning("Input dataframe is empty")
            return pd.Series(dtype='boolean')
            
        # Extract point names mentioned in the rule
        point_names = extract_point_names_from_rule(rule_expression)
        logger.debug(f"Point names in rule: {point_names}")
        
        # Generate data availability report if requested
        if generate_report and equip_type and equipment and point_names:
            generate_data_availability_report(equip_type, equipment, df, point_names)
        
        # Check if all required columns exist in the dataframe
        missing_columns = [col for col in point_names if col not in df.columns]
        if missing_columns:
            logger.warning(f"Missing columns in dataframe: {missing_columns}")
            # Return series with False values when columns are missing
            return pd.Series([False] * len(df), index=df.index, dtype='boolean')
        
        # Create a copy of the dataframe to avoid modifying the original
        df_copy = df.copy()
        
        # Evaluate the rule expression
        try:
            # Use eval with the dataframe in local scope
            rule_result = eval(rule_expression, {"__builtins__": {}}, {"df": df_copy, "pd": pd, "round": round})
            
            # Ensure result is a pandas Series
            if isinstance(rule_result, (bool, int, float)):
                # If result is a scalar, broadcast it to all rows
                rule_result = pd.Series([rule_result] * len(df_copy), index=df_copy.index)
            elif isinstance(rule_result, pd.DataFrame):
                # If result is a DataFrame, take the first column or combine somehow
                if len(rule_result.columns) == 1:
                    rule_result = rule_result.iloc[:, 0]
                else:
                    # If multiple columns, you might want to combine them (e.g., any True)
                    rule_result = rule_result.any(axis=1)
            elif not isinstance(rule_result, pd.Series):
                # Convert other types to Series
                rule_result = pd.Series(rule_result, index=df_copy.index)
                
        except Exception as e:
            logger.error(f"Error evaluating rule expression: {str(e)}")
            # Return series with False values when evaluation fails
            return pd.Series([False] * len(df), index=df.index, dtype='boolean')
        
        # Convert to boolean Series
        try:
            result_series = rule_result.astype('boolean')
        except:
            # If conversion fails, convert manually
            result_series = pd.Series([bool(x) if pd.notna(x) else False for x in rule_result], 
                                    index=rule_result.index, dtype='boolean')
                
        logger.info(f"Rule evaluation completed. Result length: {len(result_series)}")
        return result_series
        
    except Exception as e:
        logger.error(f"Error in general_rule_check: {str(e)}")
        raise


def load_rules_from_csv(csv_path):
    """
    Load FDD rules from a CSV file.
    
    Args:
        csv_path (str): Path to the CSV file containing rules
        
    Returns:
        list: List of tuples (rule_id, rule_expression)
    """
    try:
        rules_df = pd.read_csv(csv_path)
        rules = []
        
        for _, row in rules_df.iterrows():
            rule_id = row['rule_id']
            rule_expression = row['rule_expression']
            rules.append((rule_id, rule_expression))
            
        logger.info(f"Loaded {len(rules)} rules from {csv_path}")
        return rules
        
    except Exception as e:
        logger.error(f"Error loading rules from CSV: {str(e)}")
        raise


def collect_all_point_names_from_rules(rules):
    """
    Collect all unique point names from a list of rules.
    
    Args:
        rules (list): List of rules (rule_id, rule_expression) tuples
        
    Returns:
        list: List of unique point names found across all rules
    """
    all_point_names = set()
    
    for rule_id, rule_expression in rules:
        point_names = extract_point_names_from_rule(rule_expression)
        all_point_names.update(point_names)
    
    return sorted(list(all_point_names))


def get_duration_and_ranges(boolean_series, interval='15m'):
    """
    Calculate duration, ranges, and consecutive violations from a boolean series.
    
    Args:
        boolean_series (pandas.Series): Boolean series with datetime index
        interval (str): Data interval (e.g., '15m')
        
    Returns:
        dict: Dictionary with 'duration' (in minutes), 'ranges' (list of tuples), 
              and 'consecutive_violations' (number of separate violation periods)
    """
    try:
        if boolean_series.empty or not boolean_series.any():
            return {"duration": 0, "ranges": [], "consecutive_violations": 0}
        
        # Convert interval to minutes
        interval_minutes = pd.Timedelta(interval).total_seconds() / 60
        
        # Find consecutive True periods
        true_mask = boolean_series.fillna(False)  # Treat NaN as False
        
        # Find changes in the boolean series
        changes = true_mask.diff().fillna(False)
        start_points = true_mask.index[changes & true_mask]  # Where True periods start
        end_points = true_mask.index[changes & ~true_mask]   # Where True periods end
        
        # Handle case where series starts with True
        if len(true_mask) > 0 and true_mask.iloc[0]:
            start_points = start_points.insert(0, true_mask.index[0])
        
        # Handle case where series ends with True
        if len(true_mask) > 0 and true_mask.iloc[-1]:
            end_points = end_points.insert(len(end_points), true_mask.index[-1])
        
        # Create ranges
        ranges = []
        for i in range(min(len(start_points), len(end_points))):
            start_time = start_points[i]
            end_time = end_points[i]
            ranges.append((start_time.strftime('%Y-%m-%d %H:%M:%S'), 
                          end_time.strftime('%Y-%m-%d %H:%M:%S')))
        
        # Calculate total duration
        total_true_count = true_mask.sum()
        duration_minutes = total_true_count * interval_minutes
        
        # Number of consecutive violations is the number of separate ranges
        consecutive_violations = len(ranges)
        
        return {
            "duration": float(duration_minutes),
            "ranges": ranges,
            "consecutive_violations": consecutive_violations
        }
        
    except Exception as e:
        logger.error(f"Error calculating duration and ranges: {str(e)}")
        return {"duration": 0, "ranges": [], "consecutive_violations": 0}


def run_fdd_analysis(start_date, end_date, equip_type, equipment, rule, interval='15m'):
    """
    Run FDD analysis for a specific equipment using multiple rules.
    
    Args:
        start_date (str): Start date for data retrieval
        end_date (str): End date for data retrieval  
        equip_type (str): Equipment type
        equipment (str): Equipment name
        rule (tuple): Rule (rule_id, rule_expression) tuple
        interval (str): Data interval (default: '15m')
        
    Returns:
        dict: Dictionary with rule results and summary statistics including duration and ranges
    """
    try:
        logger.info(f"Starting FDD analysis for {equip_type}/{equipment} from {start_date} to {end_date}")
        
        # Get data from InfluxDB
        with InfluxDBManager() as client_manager:
            df = get_dataframe_from_influx(
                start_date=start_date,
                end_date=end_date,
                equip_type=equip_type,
                equipment=equipment,
                interval=interval,
                client_manager=client_manager
            )
            
        if df.empty:
            logger.warning("No data retrieved for FDD analysis")
            return {"error": "No data available"}
            
        # Collect all point names from all rules for comprehensive reporting
        all_point_names = collect_all_point_names_from_rules([rule])
        
        # Generate comprehensive data availability report
        availability_info = generate_data_availability_report(
            equip_type, equipment, df, all_point_names
        )
        
        # Run each rule
        results = {}

        try:
            rule_id, rule_expression = rule
            rule_result = general_rule_check(df, rule, 
                                            equip_type=equip_type, equipment=equipment,
                                            generate_report=False)  # Don't generate individual reports
            results[f"{rule_id}"] = rule_result
            
            # Check if rule evaluation returned an error (all False values might indicate an error)
            # We need to check if this is a real "all False" result or an error condition
            if rule_result.empty:
                rule_summary = {
                    "rule_expression": rule_expression,
                    "error": "Rule evaluation returned empty result - possibly due to syntax error or missing columns"
                }
            elif len(rule_result) == len(df) and not rule_result.any() and rule_result.dtype == 'boolean':
                # This could be either a legitimate "no violations" or an error condition
                # We need to check if the rule expression is syntactically valid
                try:
                    # Try to parse the rule expression to check for syntax errors
                    compile(rule_expression, '<string>', 'eval')
                    
                    # Check if required columns exist
                    point_names = extract_point_names_from_rule(rule_expression)
                    missing_columns = [col for col in point_names if col not in df.columns]
                    
                    if missing_columns:
                        rule_summary = {
                            "rule_expression": rule_expression,
                            "error": f"Missing required columns: {missing_columns}"
                        }
                    else:
                        # Legitimate "no violations" result
                        total_violations = int(rule_result.sum()) if pd.notna(rule_result.sum()) else 0
                        total_points = len(rule_result)
                        violation_percentage = (total_violations / total_points * 100) if total_points > 0 else 0
                        
                        # Get duration and ranges
                        duration_info = get_duration_and_ranges(rule_result, interval)

                        rule_summary = {
                            "rule_expression": rule_expression,
                            "total_violations": total_violations,
                            "total_points": total_points,
                            "violation_percentage": round(violation_percentage, 2),
                            "duration_minutes": duration_info["duration"],
                            "consecutive_violations": duration_info["consecutive_violations"],
                            "true_ranges": duration_info["ranges"]
                        }
                        
                except SyntaxError as se:
                    rule_summary = {
                        "rule_expression": rule_expression,
                        "error": f"Syntax error in rule expression: {str(se)}"
                    }
                except Exception as ve:
                    rule_summary = {
                        "rule_expression": rule_expression,
                        "error": f"Rule validation error: {str(ve)}"
                    }
            else:
                # Normal case with valid results
                total_violations = int(rule_result.sum()) if pd.notna(rule_result.sum()) else 0
                total_points = len(rule_result)
                violation_percentage = (total_violations / total_points * 100) if total_points > 0 else 0
                
                # Get duration and ranges
                duration_info = get_duration_and_ranges(rule_result, interval)

                rule_summary = {
                    "rule_expression": rule_expression,
                    "total_violations": total_violations,
                    "total_points": total_points,
                    "violation_percentage": round(violation_percentage, 2),
                    "duration_minutes": duration_info["duration"],
                    "consecutive_violations": duration_info["consecutive_violations"],
                    "true_ranges": duration_info["ranges"]
                }
                
        except Exception as e:
            logger.error(f"Error processing rule {rule_id}: {str(e)}")
            rule_summary = {
                "rule_expression": rule_expression,
                "error": str(e)
            }
                
        return {
            "equipment_info": {
                "equip_type": equip_type,
                "equipment": equipment,
                "date_range": f"{start_date} to {end_date}",
                "data_points": len(df),
                "interval": interval
            },
            "data_availability": availability_info,
            "rule_results": results,
            "rule_summary": rule_summary
        }
        
    except Exception as e:
        logger.error(f"Error in FDD analysis: {str(e)}")
        return {"error": str(e)}


if __name__ == "__main__":
    # Example usage of the FDD functionality
    
    # Test parameters
    test_start_date = "2025-08-26"
    test_end_date = "2025-09-09"
    # test_equip_type = "CH"
    # test_equipment = "WCC_03"
    
    print("=== FDD Engine Test ===")
    # Load rules from database
    try:
        db = JediFDDDatabase()
        df_fdd_lib = db.get_all_rules()
        print(f"Loaded {len(df_fdd_lib)} rules from database")

        fdd_results = {}

        for index, row in df_fdd_lib.iterrows():
            equip_type = row["equip_type"]
            equipment = row["target"]
            rule = (row["rule_id"], row["rule_expr"])
            type = row['topic']
            severity = row['severity']

            print(f"Processing rule {row['rule_id']} for {equip_type}/{equipment}")

            # Run FDD analysis
            result = run_fdd_analysis(
                start_date=test_start_date,
                end_date=test_end_date,
                equip_type=equip_type,
                equipment=equipment,
                rule=rule,
                interval='15m'
            )

            rule_summary = result.get("rule_summary", {})
            
            # Store fault periods in database instead of pickle
            if rule_summary and rule_summary.get('ranges'):
                # Convert ranges to list of (start_time, end_time) strings
                fault_periods = []
                for start_dt, end_dt in rule_summary['ranges']:
                    start_str = start_dt.strftime('%Y-%m-%d %H:%M:%S')
                    end_str = end_dt.strftime('%Y-%m-%d %H:%M:%S')
                    fault_periods.append((start_str, end_str))
                
                # Upsert fault periods to database
                db.upsert_fault_periods(row['rule_id'], fault_periods)
                print(f"  Stored {len(fault_periods)} fault periods for rule {row['rule_id']}")
            else:
                # No faults found, clear any existing faults
                db.upsert_fault_periods(row['rule_id'], [])
                print(f"  No faults found for rule {row['rule_id']}")

            fdd_results[f"{row['rule_id']}"] = rule_summary

        print(f"FDD analysis complete. Processed {len(df_fdd_lib)} rules.")
        # Keep pickle for backward compatibility during transition
        pickle.dump(fdd_results, open("fdd_test_results.pkl", "wb"))
                    
    except Exception as e:
        print(f"Error running FDD test: {str(e)}")
        
    # # Run availability check for all CH equipments
    # print("\n=== Running Availability Check for All CH Equipments ===")

    # from get_data import get_all_equipment_list

    # try:
    #     # Load rules to get all point names
    #     rules = load_rules_from_csv("rules_test_with_ids.csv")
    #     all_point_names = collect_all_point_names_from_rules(rules)
    #     print(f"Checking availability for {len(all_point_names)} point names across all CH equipments")
        
    #     # Get all CH equipments
    #     with InfluxDBManager() as client_manager:
    #         equipment_list = get_all_equipment_list(
    #             client_manager=client_manager,
    #             start_date=test_start_date,
    #             end_date=test_end_date
    #         )
        
    #     # Filter for CH equipments only
    #     ch_equipments = [eq for eq in equipment_list if eq[0] == 'CH']
    #     print(f"Found {len(ch_equipments)} CH equipments: {ch_equipments}")
        
    #     if ch_equipments:
    #         # Process each CH equipment
    #         for equip_type, equipment in ch_equipments:
    #             print(f"\nProcessing {equip_type}/{equipment}...")
    #             try:
    #                 # Get data for this equipment
    #                 with InfluxDBManager() as client_manager:
    #                     df = get_dataframe_from_influx(
    #                         start_date=test_start_date,
    #                         end_date=test_end_date,
    #                         equip_type=equip_type,
    #                         equipment=equipment,
    #                         interval='15m',
    #                         client_manager=client_manager
    #                     )
                    
    #                 if not df.empty:
    #                     # Generate availability report
    #                     availability_info = generate_data_availability_report(
    #                         equip_type, equipment, df, all_point_names
    #                     )
                        
    #                     # Show summary for this equipment
    #                     point_info = {k: v for k, v in availability_info.items() if k not in ['equip_type', 'equipment']}
    #                     missing_points = [k for k, v in point_info.items() if v == -1]
    #                     available_points = [k for k, v in point_info.items() if v > 0]
                        
    #                     print(f"  Data points: {len(df)}")
    #                     print(f"  Available point names: {len(available_points)}")
    #                     print(f"  Missing point names: {len(missing_points)}")
    #                     if missing_points:
    #                         print(f"  Missing: {missing_points[:5]}{'...' if len(missing_points) > 5 else ''}")
    #                 else:
    #                     print(f"  No data available for {equip_type}/{equipment}")
                        
    #             except Exception as e:
    #                 print(f"  Error processing {equip_type}/{equipment}: {str(e)}")
            
    #         print(f"\n=== Availability Check Complete ===")
    #         print(f"Report saved to: data_availability_report.csv")
    #         print(f"Total equipments processed: {len(ch_equipments)}")
    #     else:
    #         print("No CH equipments found in the specified date range")
            
    # except Exception as e:
    #     print(f"Error running availability check: {str(e)}")
        
    # # Test individual rule function
    # print("\n=== Testing individual rule ===")
    # try:
    #     # Get some test data
    #     with InfluxDBManager() as client_manager:
    #         df = get_dataframe_from_influx(
    #             start_date=test_start_date,
    #             end_date=test_end_date,
    #             equip_type=test_equip_type,
    #             equipment=test_equipment,
    #             interval='15m',
    #             client_manager=client_manager
    #         )
            
    #     if not df.empty:
    #         # Test a simple rule
    #         test_rule = (0, "((df['.available_status']>0) & (df['.cop_ll']< 3.5)).rolling(24).min()>0")
    #         result = general_rule_check(df, test_rule)
    #         print(f"Test rule result type: {type(result)}")
    #         print(f"Test rule result length: {len(result)}")
    #         if not result.empty:
    #             print(f"True violations count: {result.sum()}")
    #             print(f"Sample values: {result.head()}")
                
    #             # Test duration and ranges calculation
    #             duration_info = get_duration_and_ranges(result, '15m')
    #             print(f"Duration: {duration_info['duration']} minutes")
    #             print(f"Number of True ranges: {len(duration_info['ranges'])}")
    #             if duration_info['ranges']:
    #                 print(f"First range: {duration_info['ranges'][0]}")
    #     else:
    #         print("No test data available")
            
    # except Exception as e:
    #     print(f"Error in individual rule test: {str(e)}")