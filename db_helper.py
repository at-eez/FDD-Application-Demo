"""
Database helper functions for FDD system
Provides interface to jedi_fdd.db for rules and fault data
"""

import sqlite3
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger


class JediFDDDatabase:
    """Database interface for JEDI FDD system"""
    
    def __init__(self, db_path: str = "jedi_fdd.db"):
        self.db_path = db_path
        
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def get_all_rules(self) -> pd.DataFrame:
        """
        Get all rules from jedi_rule table
        
        Returns:
            pd.DataFrame: DataFrame with rule information
        """
        query = """
        SELECT jru_id as rule_id, 
               jru_jet_name as equip_type,
               jru_jeq_name as target, 
               jru_name as title,
               jru_severity as severity,
               jru_topic as topic,
               jru_rule as rule_expr,
               jru_desc as description,
               jru_action as action
        FROM jedi_rule
        ORDER BY jru_id
        """
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn)
    
    def get_rule_by_id(self, rule_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific rule by ID
        
        Args:
            rule_id (int): Rule ID
            
        Returns:
            dict or None: Rule information
        """
        query = """
        SELECT jru_id as rule_id, 
               jru_jet_name as equip_type,
               jru_jeq_name as target, 
               jru_name as title,
               jru_severity as severity,
               jru_topic as topic,
               jru_rule as rule_expr,
               jru_desc as description,
               jru_action as action
        FROM jedi_rule
        WHERE jru_id = ?
        """
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (rule_id,))
            row = cursor.fetchone()
            
            if row:
                columns = [desc[0] for desc in cursor.description]
                return dict(zip(columns, row))
            return None
    
    def get_rules_for_equipment(self, equip_type: str, equipment: str) -> pd.DataFrame:
        """
        Get all rules for a specific equipment
        
        Args:
            equip_type (str): Equipment type (e.g., 'CH')
            equipment (str): Equipment name (e.g., 'WCC_02')
            
        Returns:
            pd.DataFrame: Rules for the equipment
        """
        query = """
        SELECT jru_id as rule_id, 
               jru_jet_name as equip_type,
               jru_jeq_name as target, 
               jru_name as title,
               jru_severity as severity,
               jru_topic as topic,
               jru_rule as rule_expr,
               jru_desc as description,
               jru_action as action
        FROM jedi_rule
        WHERE jru_jet_name = ? AND jru_jeq_name = ?
        ORDER BY jru_id
        """
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=(equip_type, equipment))
    
    def upsert_fault_periods(self, rule_id: int, fault_periods: List[Tuple[str, str]]):
        """
        Upsert fault periods for a rule (delete existing, insert new)
        
        Args:
            rule_id (int): Rule ID
            fault_periods (list): List of (start_time, end_time) tuples
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Delete existing fault periods for this rule
            cursor.execute("DELETE FROM jedi_fault WHERE jfa_jru_id = ?", (rule_id,))
            
            # Insert new fault periods
            for start_time, end_time in fault_periods:
                cursor.execute("""
                    INSERT INTO jedi_fault (jfa_jru_id, start_time, end_time)
                    VALUES (?, ?, ?)
                """, (rule_id, start_time, end_time))
            
            conn.commit()
            logger.info(f"Upserted {len(fault_periods)} fault periods for rule {rule_id}")
    
    def upsert_fault_periods_for_date_range(self, rule_id: int, fault_periods: List[Tuple[str, str]], 
                                           start_date: str, end_date: str):
        """
        Upsert fault periods for a rule within a specific date range only.
        Preserves existing fault periods outside the date range.
        
        Args:
            rule_id (int): Rule ID
            fault_periods (list): List of (start_time, end_time) tuples for the new fault periods
            start_date (str): Start date of the recalculation range (YYYY-MM-DD)
            end_date (str): End date of the recalculation range (YYYY-MM-DD)
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Convert dates to datetime strings for comparison
            start_datetime = f"{start_date} 00:00:00"
            end_datetime = f"{end_date} 23:59:59"
            
            # Delete existing fault periods for this rule ONLY within the date range
            # We need to delete fault periods that overlap with our recalculation range
            cursor.execute("""
                DELETE FROM jedi_fault 
                WHERE jfa_jru_id = ? 
                AND ((start_time <= ? AND end_time >= ?)
                     OR (start_time >= ? AND start_time <= ?)
                     OR (end_time >= ? AND end_time <= ?))
            """, (rule_id, 
                  end_datetime, start_datetime,  # Overlapping case 1
                  start_datetime, end_datetime,  # Overlapping case 2  
                  start_datetime, end_datetime)) # Overlapping case 3
            
            deleted_count = cursor.rowcount
            
            # Insert new fault periods
            for start_time, end_time in fault_periods:
                cursor.execute("""
                    INSERT INTO jedi_fault (jfa_jru_id, start_time, end_time)
                    VALUES (?, ?, ?)
                """, (rule_id, start_time, end_time))
            
            conn.commit()
            logger.info(f"Updated fault periods for rule {rule_id} in date range {start_date} to {end_date}: "
                       f"deleted {deleted_count} existing periods, inserted {len(fault_periods)} new periods")
    
    def get_faults_by_time_range(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Get all faults within a time range
        
        Args:
            start_date (str): Start date (YYYY-MM-DD)
            end_date (str): End date (YYYY-MM-DD)
            
        Returns:
            pd.DataFrame: Faults with rule information
        """
        query = """
        SELECT f.jfa_id,
               f.jfa_jru_id as rule_id,
               f.start_time,
               f.end_time,
               r.jru_jet_name as equip_type,
               r.jru_jeq_name as target,
               r.jru_name as title,
               r.jru_severity as severity,
               r.jru_topic as topic,
               r.jru_rule as rule_expr,
               r.jru_desc as description,
               r.jru_action as action
        FROM jedi_fault f
        JOIN jedi_rule r ON f.jfa_jru_id = r.jru_id
        WHERE (f.start_time <= ? AND f.end_time >= ?)
           OR (f.start_time >= ? AND f.start_time <= ?)
           OR (f.end_time >= ? AND f.end_time <= ?)
        ORDER BY f.start_time, f.jfa_jru_id
        """
        
        # Convert dates to datetime strings for comparison
        start_datetime = f"{start_date} 00:00:00"
        end_datetime = f"{end_date} 23:59:59"
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=(
                end_datetime, start_datetime,  # Overlapping case 1
                start_datetime, end_datetime,  # Overlapping case 2
                start_datetime, end_datetime   # Overlapping case 3
            ))
    
    def get_faults_for_rule(self, rule_id: int, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        Get faults for a specific rule, optionally filtered by time range
        
        Args:
            rule_id (int): Rule ID
            start_date (str, optional): Start date (YYYY-MM-DD)
            end_date (str, optional): End date (YYYY-MM-DD)
            
        Returns:
            pd.DataFrame: Fault periods for the rule
        """
        base_query = """
        SELECT jfa_id, jfa_jru_id as rule_id, start_time, end_time
        FROM jedi_fault
        WHERE jfa_jru_id = ?
        """
        
        params = [rule_id]
        
        if start_date and end_date:
            start_datetime = f"{start_date} 00:00:00"
            end_datetime = f"{end_date} 23:59:59"
            base_query += """
            AND ((start_time <= ? AND end_time >= ?)
                 OR (start_time >= ? AND start_time <= ?)
                 OR (end_time >= ? AND end_time <= ?))
            """
            params.extend([end_datetime, start_datetime, start_datetime, end_datetime, start_datetime, end_datetime])
        
        base_query += " ORDER BY start_time"
        
        with self.get_connection() as conn:
            return pd.read_sql_query(base_query, conn, params=params)
    
    def update_rule(self, rule_id: int, rule_data: Dict[str, Any]):
        """
        Update rule details in jedi_rule table
        
        Args:
            rule_id (int): Rule ID to update
            rule_data (dict): Dictionary with rule fields to update
                             Valid keys: jru_name, jru_severity, jru_topic, jru_rule, jru_desc, jru_action
        """
        # Valid fields that can be updated (excluding ID and equipment info)
        valid_fields = ['jru_name', 'jru_severity', 'jru_topic', 'jru_rule', 'jru_desc', 'jru_action']
        
        # Filter to only valid fields
        update_fields = {k: v for k, v in rule_data.items() if k in valid_fields}
        
        if not update_fields:
            logger.warning("No valid fields provided for rule update")
            return
        
        # Build update query
        set_clause = ", ".join([f"{field} = ?" for field in update_fields.keys()])
        query = f"UPDATE jedi_rule SET {set_clause} WHERE jru_id = ?"
        
        params = list(update_fields.values()) + [rule_id]
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            logger.info(f"Updated rule {rule_id} with fields: {list(update_fields.keys())}")
    
    def insert_new_rule(self, rule_data: Dict[str, Any]) -> int:
        """
        Insert a new rule into jedi_rule table
        
        Args:
            rule_data (dict): Dictionary with rule fields
                             Required keys: jru_jet_name, jru_jeq_name, jru_rule, jru_desc
                             Optional keys: jru_name, jru_severity, jru_topic, jru_action
        
        Returns:
            int: The ID of the newly created rule
        """
        # Required fields
        required_fields = ['jru_jet_name', 'jru_jeq_name', 'jru_rule', 'jru_desc']
        
        # Check if all required fields are present
        for field in required_fields:
            if field not in rule_data or not rule_data[field]:
                raise ValueError(f"Required field '{field}' is missing or empty")
        
        # All possible fields with defaults
        all_fields = {
            'jru_jet_name': rule_data['jru_jet_name'],
            'jru_jeq_name': rule_data['jru_jeq_name'],
            'jru_name': rule_data.get('jru_name', ''),
            'jru_severity': rule_data.get('jru_severity', 'medium'),
            'jru_topic': rule_data.get('jru_topic', ''),
            'jru_rule': rule_data['jru_rule'],
            'jru_desc': rule_data['jru_desc'],
            'jru_action': rule_data.get('jru_action', '')
        }
        
        # Build insert query
        fields = list(all_fields.keys())
        placeholders = ', '.join(['?' for _ in fields])
        query = f"INSERT INTO jedi_rule ({', '.join(fields)}) VALUES ({placeholders})"
        
        params = list(all_fields.values())
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            new_rule_id = cursor.lastrowid
            conn.commit()
            logger.info(f"Inserted new rule with ID {new_rule_id}")
            return new_rule_id
    
    def delete_rule(self, rule_id: int) -> bool:
        """
        Delete a rule and all its associated fault data
        
        Args:
            rule_id (int): Rule ID to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # First delete all fault periods for this rule
                cursor.execute("DELETE FROM jedi_fault WHERE jfa_jru_id = ?", (rule_id,))
                fault_count = cursor.rowcount
                
                # Then delete the rule itself
                cursor.execute("DELETE FROM jedi_rule WHERE jru_id = ?", (rule_id,))
                rule_deleted = cursor.rowcount
                
                conn.commit()
                
                if rule_deleted > 0:
                    logger.info(f"Successfully deleted rule {rule_id} and {fault_count} associated fault periods")
                    return True
                else:
                    logger.warning(f"Rule {rule_id} not found for deletion")
                    return False
                    
        except Exception as e:
            logger.error(f"Error deleting rule {rule_id}: {str(e)}")
            return False


def calculate_fault_summary(faults_df: pd.DataFrame, data_interval_minutes: int = 15) -> Dict[str, Any]:
    """
    Calculate summary statistics from fault periods
    
    Args:
        faults_df (pd.DataFrame): DataFrame with start_time and end_time columns
        data_interval_minutes (int): Data interval in minutes
        
    Returns:
        dict: Summary with total_violations, violation_percentage, duration_minutes, consecutive_violations
    """
    if faults_df.empty:
        return {
            'duration_minutes': 0,
            'consecutive_violations': 0,
        }
    
    total_duration_minutes = 0
    consecutive_violations = len(faults_df)
    
    # Calculate total duration from fault periods
    for _, row in faults_df.iterrows():
        start_time = pd.to_datetime(row['start_time'])
        end_time = pd.to_datetime(row['end_time'])
        duration = (end_time - start_time).total_seconds() / 60
        total_duration_minutes += duration
    
    
    return {
        'duration_minutes': total_duration_minutes,
        'consecutive_violations': consecutive_violations,
    }

def format_duration_minutes(minutes):
    """Convert minutes to formatted duration string"""
    if minutes == 0:
        return "0h 0m"
    
    # Convert to int to remove decimal places
    minutes = int(minutes)
    hours = minutes // 60
    mins = minutes % 60
    
    if hours > 0 and mins > 0:
        return f"{hours}hr {mins}min"
    elif hours > 0:
        return f"{hours}hr"
    else:
        return f"{mins}min"

def get_fdd_summary_for_dashboard(start_date: str, end_date: str, data_interval_minutes: int = 15) -> pd.DataFrame:
    """
    Get FDD summary data for dashboard display
    
    Args:
        start_date (str): Start date (YYYY-MM-DD)
        end_date (str): End date (YYYY-MM-DD)
        data_interval_minutes (int): Data interval in minutes
        
    Returns:
        pd.DataFrame: Summary data for dashboard
    """
    db = JediFDDDatabase()
    
    # Get all faults in the time range
    faults_df = db.get_faults_by_time_range(start_date, end_date)
    
    if faults_df.empty:
        return pd.DataFrame()
    
    # Group by rule to calculate summary statistics
    summary_data = []
    
    for rule_id, rule_group in faults_df.groupby('rule_id'):
        # Get rule info (from first row since all rows have same rule info)
        rule_info = rule_group.iloc[0]
        
        # Calculate summary statistics
        fault_summary = calculate_fault_summary(rule_group, data_interval_minutes)

        summary_row = {
            'rule_id': rule_id,
            'equip_type': rule_info['equip_type'],
            'target': rule_info['target'],
            'title': rule_info['title'],
            'severity': rule_info['severity'],
            'topic': rule_info['topic'],
            'rule_expr': rule_info['rule_expr'],
            'description': rule_info['description'],
            'action': rule_info['action'],
            'duration': format_duration_minutes(fault_summary['duration_minutes']),
            'consecutive_violations': fault_summary['consecutive_violations'],
        }
        summary_data.append(summary_row)
    
    return pd.DataFrame(summary_data)


def get_fault_timeline_data(rule_id: int, start_date: str = None, end_date: str = None) -> List[Tuple[str, str]]:
    """
    Get fault timeline data for visualization
    
    Args:
        rule_id (int): Rule ID
        start_date (str, optional): Start date filter
        end_date (str, optional): End date filter
        
    Returns:
        list: List of (start_time, end_time) tuples
    """
    db = JediFDDDatabase()
    faults_df = db.get_faults_for_rule(rule_id, start_date, end_date)
    
    if faults_df.empty:
        return []
    
    return [(row['start_time'], row['end_time']) for _, row in faults_df.iterrows()]


# Helper functions for backward compatibility with existing code

def convert_fault_periods_to_legacy_format(fault_periods: List[Tuple[str, str]]) -> Dict[str, Any]:
    """
    Convert fault periods from database format to legacy format for visualization
    
    Args:
        fault_periods (list): List of (start_time, end_time) tuples
        
    Returns:
        dict: Legacy format with 'true_ranges' key
    """
    if not fault_periods:
        return {'true_ranges': []}
    
    # Convert to the format expected by visualization code
    true_ranges = []
    for start_time, end_time in fault_periods:
        # Convert to pandas datetime for compatibility
        start_dt = pd.to_datetime(start_time)
        end_dt = pd.to_datetime(end_time)
        true_ranges.append((start_dt, end_dt))
    
    return {'true_ranges': true_ranges}


def recalculate_rule_and_update_faults(rule_id: int, rule_expr: str, equip_type: str, equipment: str, 
                                       start_date: str = "2025-08-26", end_date: str = "2025-09-09") -> Dict[str, Any]:
    """
    Recalculate FDD analysis for a specific rule and update fault periods in database.
    Only updates fault periods within the specified date range, preserving existing data outside the range.
    
    Args:
        rule_id (int): Rule ID
        rule_expr (str): Rule expression (pandas expression)
        equip_type (str): Equipment type
        equipment (str): Equipment name
        start_date (str): Start date for analysis (default: 2025-08-26)
        end_date (str): End date for analysis (default: 2025-09-09)
        
    Returns:
        dict: Result with success status and details
    """
    from fdd_rule_check import run_fdd_analysis
    
    try:
        logger.info(f"Recalculating rule {rule_id} for {equip_type}/{equipment} from {start_date} to {end_date}")
        
        # Create rule tuple for analysis
        rule = (rule_id, rule_expr)
        
        # Run FDD analysis
        result = run_fdd_analysis(
            start_date=start_date,
            end_date=end_date,
            equip_type=equip_type,
            equipment=equipment,
            rule=rule,
            interval='15m'
        )
        
        if "error" in result:
            return {"success": False, "error": result["error"]}
        
        # Check if rule_summary has an error
        rule_summary = result.get("rule_summary", {})
        if "error" in rule_summary:
            return {"success": False, "error": rule_summary["error"]}
        
        # Extract fault periods from the result
        if 'true_ranges' in rule_summary and rule_summary['true_ranges']:
            # Convert string ranges to tuples for database
            fault_periods = []
            for start_str, end_str in rule_summary['true_ranges']:
                fault_periods.append((start_str, end_str))
        else:
            fault_periods = []  # No violations found
        
        # Update fault periods in database using date range-specific method
        db = JediFDDDatabase()
        db.upsert_fault_periods_for_date_range(rule_id, fault_periods, start_date, end_date)
        
        return {
            "success": True,
            "fault_periods_count": len(fault_periods),
            "duration_minutes": rule_summary.get('duration_minutes', 0),
            "consecutive_violations": rule_summary.get('consecutive_violations', 0)
        }
        
    except Exception as e:
        logger.error(f"Error recalculating rule {rule_id}: {str(e)}")
        return {"success": False, "error": str(e)}


def get_legacy_fdd_results_format(start_date: str, end_date: str) -> Dict[str, Dict[str, Any]]:
    """
    Get FDD results in legacy format for backward compatibility
    
    Args:
        start_date (str): Start date (YYYY-MM-DD)
        end_date (str): End date (YYYY-MM-DD)
        
    Returns:
        dict: FDD results in legacy format (rule_id -> result_dict)
    """
    db = JediFDDDatabase()
    faults_df = db.get_faults_by_time_range(start_date, end_date)
    
    legacy_results = {}
    
    if faults_df.empty:
        return legacy_results
    
    # Group by rule_id
    for rule_id, rule_group in faults_df.groupby('rule_id'):
        # Get fault periods
        fault_periods = [(row['start_time'], row['end_time']) for _, row in rule_group.iterrows()]
        
        # Calculate summary
        fault_summary = calculate_fault_summary(rule_group)
        
        # Create legacy format
        legacy_results[str(rule_id)] = {
            'true_ranges': fault_periods,
            'total_violations': fault_summary['total_violations'],
            'violation_percentage': fault_summary['violation_percentage'],
            'duration_minutes': fault_summary['duration_minutes'],
            'consecutive_violations': fault_summary['consecutive_violations'],
            'total_points': fault_summary['total_points']
        }
    
    return legacy_results


if __name__ == "__main__":
    # Test the database helper functions
    db = JediFDDDatabase()
    
    print("=== Testing Database Helper Functions ===")
    
    # Test getting all rules
    rules_df = db.get_all_rules()
    print(f"Total rules: {len(rules_df)}")
    
    # Test getting summary for a date range
    summary_df = get_fdd_summary_for_dashboard("2025-08-26", "2025-09-08")
    print(f"Summary entries: {len(summary_df)}")
    
    if not summary_df.empty:
        print("Sample summary:")
        print(summary_df[['rule_id', 'target', 'total_violations', 'duration_minutes']].head())
    
    # Test getting faults for a specific rule
    if not summary_df.empty:
        test_rule_id = summary_df.iloc[0]['rule_id']
        fault_timeline = get_fault_timeline_data(test_rule_id, "2025-08-26", "2025-09-08")
        print(f"Fault periods for rule {test_rule_id}: {len(fault_timeline)}")
