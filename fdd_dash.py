import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State, callback_context
from utils import (
    Header, create_top_controls, create_table_layout, create_rule_table_layout, 
    create_visualization_layout, get_app_style, get_app_index_string, parse_date_to_hkt,
    create_empty_figures, create_no_data_figures, extract_point_names_from_rule,
    register_navigation_callback, register_apply_button_callback, 
    register_rule_modal_callbacks, register_table_selection_callback,
    create_timeline_figure, create_point_charts, create_fdd_info_display,
    get_fdd_info_placeholder_style, get_fdd_info_error_style, check_rule_changes,
    create_main_layout, get_modal_style_visible, get_modal_style_hidden,
    get_loading_style_visible, get_loading_style_hidden, get_button_style_enabled,
    get_button_style_disabled, get_error_message_style, create_error_message_div,
    get_save_button_style_enabled, get_save_button_style_disabled,
    get_recalculate_button_style_enabled, get_recalculate_button_style_disabled
)
from get_data import get_dataframe_from_influx, InfluxDBManager
from db_helper import JediFDDDatabase, get_fdd_summary_for_dashboard, get_fault_timeline_data, convert_fault_periods_to_legacy_format, recalculate_rule_and_update_faults
import pendulum

# Initialize Dash app
app = Dash(__name__, suppress_callback_exceptions=True)

# Add CSS
app.index_string = get_app_index_string()

# Initialize database connection
print("Initializing database connection...")
try:
    db = JediFDDDatabase()
    
    # Load rules from database
    rules_df = db.get_all_rules()
    print(f"Loaded {len(rules_df)} rules from database")
    
    # Initialize empty summary for initial display
    summary_df = pd.DataFrame()
    
    # Keep legacy fdd_results for backward compatibility during transition
    fdd_results = {}
    
except Exception as e:
    print(f"Error loading data: {e}")
    # Create empty dataframes as fallback
    db = None
    fdd_results = {}
    rules_df = pd.DataFrame()
    summary_df = pd.DataFrame()

# Get available options for dropdowns from rules (not from summary since it's date-dependent now)
available_equip_types = rules_df['equip_type'].unique().tolist() if not rules_df.empty else []
available_equipment = rules_df['target'].unique().tolist() if not rules_df.empty else []
available_rules = rules_df['rule_id'].unique().tolist() if not rules_df.empty else []

print(f"Available equipment types: {available_equip_types}")
print(f"Available equipment: {len(available_equipment)} items")
print(f"Available rules: {len(available_rules)} rules")

# Create layouts using utils functions
app.layout = create_main_layout(app, rules_df, available_rules, available_equipment, available_equip_types)

# Register UI callbacks from utils
register_navigation_callback(app)
register_apply_button_callback(app)
register_rule_modal_callbacks(app)
register_table_selection_callback(app)





# Main data processing callback for FDD table
@app.callback(
    Output('fdd-table', 'rowData'),
    [Input('confirm-date-button', 'n_clicks')],
    [State('date-picker-range', 'start_date'),
     State('date-picker-range', 'end_date')],
    prevent_initial_call=True
)
def update_fdd_table(n_clicks, start_date, end_date):
    # Only populate table when Apply button is clicked
    if n_clicks is None or n_clicks == 0:
        return []  # Return empty list for initial state
    
    if not start_date or not end_date:
        return []
    
    try:
        # Get FDD summary data for the selected date range from database
        summary_df = get_fdd_summary_for_dashboard(start_date, end_date)
        
        if summary_df.empty:
            return []

        # Filter to only show items with consecutive_violations > 0
        filtered_df = summary_df[summary_df['consecutive_violations'] > 0].copy().reset_index(drop=True)
        
        # Return data with index for display
        if not filtered_df.empty:
            display_data = filtered_df.copy()
            display_data.insert(0, 'index', range(1, len(display_data) + 1))
            return display_data.to_dict('records')
        else:
            return []
            
    except Exception as e:
        print(f"Error updating FDD table: {e}")
        return []

# FDD Info Display callback
@app.callback(
    Output('fdd-info-display', 'children'),
    [Input('selected-rule-store', 'data'),
     Input('rules-updated-trigger', 'data')],
    prevent_initial_call=True
)
def update_fdd_info_display(stored_data, rules_trigger):
    if not stored_data:
        return html.Div("Select an item from the FDD Overview table to view details", 
                       style=get_fdd_info_placeholder_style())
    
    try:
        rule_id = stored_data['rule_id']
        equipment = stored_data['equipment']
        equip_type = stored_data['equip_type']
        
        # Get rule information from database
        rule_info = rules_df[
            (rules_df['rule_id'] == rule_id) & 
            (rules_df['target'] == equipment)
        ]
        
        if rule_info.empty:
            return html.Div("Rule information not found", 
                           style=get_fdd_info_error_style())
        
        rule_info = rule_info.iloc[0]
        
        return create_fdd_info_display(rule_id, equipment, equip_type, rule_info)
        
    except Exception as e:
        print(f"Error updating FDD info display: {e}")
        return html.Div(f"Error loading FDD information: {str(e)}", 
                       style=get_fdd_info_error_style())

# Visualization callback
@app.callback(
    [Output('timeline-graph', 'figure'),
     Output('point-data-charts', 'children')],
    [Input('selected-rule-store', 'data'),
     Input('confirm-date-button', 'n_clicks'),
     Input('rules-updated-trigger', 'data')],
    [State('date-picker-range', 'start_date'),
     State('date-picker-range', 'end_date')],
    prevent_initial_call=True
)
def update_visualization(stored_data, n_clicks, rules_trigger, start_date, end_date):
    # Check if stored data is available
    if not stored_data:
        return create_empty_figures()
    
    try:
        selected_rule = stored_data['rule_id']
        selected_equipment = stored_data['equipment']
        selected_equip_type = stored_data['equip_type']
    except KeyError:
        return create_empty_figures()
    
    # Get the rule information from database
    rule_info = rules_df[
        (rules_df['rule_id'] == selected_rule) & 
        (rules_df['target'] == selected_equipment)
    ]
    
    if rule_info.empty:
        return create_no_data_figures(selected_rule, selected_equipment)
    
    rule_info = rule_info.iloc[0]
    rule_expr = rule_info['rule_expr']
    
    # Get fault timeline data from database
    fault_periods = get_fault_timeline_data(selected_rule, start_date, end_date)
    # Convert to legacy format for backward compatibility
    fdd_result = convert_fault_periods_to_legacy_format(fault_periods)
    
    if not fdd_result.get('true_ranges'):
        # No violations found - create empty timeline
        fig_timeline = go.Figure()
        fig_timeline.update_layout(
            title=f"Fault Timeline for {selected_equipment} - Rule {selected_rule}: {rule_info['title']}",
            xaxis_title="Time",
            yaxis_title="Status", 
            annotations=[{
                'text': 'No violations detected for this rule',
                'xref': 'paper', 'yref': 'paper', 'x': 0.5, 'y': 0.5,
                'showarrow': False, 'font': {'size': 16}
            }],
            plot_bgcolor='white',
            paper_bgcolor='white',
            font={'color': '#2c3e50', 'size': 12}
        )
        
        return fig_timeline, []
    
    # Get data for visualization
    try:
        # Convert dates to HKT
        start_hkt = parse_date_to_hkt(start_date, "00:00:00")
        end_hkt = parse_date_to_hkt(end_date, "23:59:59")
        
        start_date_str = start_hkt.format('YYYY-MM-DD')
        end_date_str = end_hkt.format('YYYY-MM-DD')
        
        # Get data from InfluxDB for the selected equipment
        with InfluxDBManager() as client_manager:
            df = get_dataframe_from_influx(
                start_date=start_date_str,
                end_date=end_date_str,
                equip_type=selected_equip_type,
                equipment=selected_equipment,
                interval='15m',
                client_manager=client_manager
            )
        
        if df.empty:
            fig_timeline = go.Figure()
            fig_timeline.update_layout(
                title=f"No data available for {selected_equipment} ({start_date_str} to {end_date_str})",
                plot_bgcolor='white', paper_bgcolor='white',
                font={'color': '#2c3e50', 'size': 12}
            )
            return fig_timeline, []
        
        # Extract point names from rule expression
        point_names = extract_point_names_from_rule(rule_expr)
        print(f"Point names in rule: {point_names}")
        
        # Create timeline figure
        fig_timeline = create_timeline_figure(df, fdd_result, rule_info, selected_equipment)
        
        # Create charts for each point mentioned in the rule
        point_charts = create_point_charts(df, point_names, fdd_result, selected_equipment, rule_info)
        
        return fig_timeline, point_charts
        
    except Exception as e:
        print(f"Error in visualization: {e}")
        fig_timeline = go.Figure()
        fig_timeline.update_layout(
            title=f"Error loading data: {str(e)}",
            plot_bgcolor='white', paper_bgcolor='white',
            font={'color': '#2c3e50', 'size': 12}
        )
        return fig_timeline, []

# Rule table selection callback
@app.callback(
    [Output('rule-modal', 'style'),
     Output('original-rule-store', 'data'),
     Output('edit-rule-id', 'value'),
     Output('edit-equip-type', 'value'),
     Output('edit-equipment', 'value'),
     Output('edit-title', 'value'),
     Output('edit-severity', 'value'),
     Output('edit-topic', 'value'),
     Output('edit-rule-expr', 'value'),
     Output('edit-description', 'value'),
     Output('edit-action', 'value'),
     Output('rule-error-message', 'children', allow_duplicate=True),
     Output('rule-error-message', 'style', allow_duplicate=True)],
    [Input('rule-table', 'selectedRows')],
    prevent_initial_call=True
)
def show_rule_modal(selected_rows):
    if not selected_rows or len(selected_rows) == 0:
        return (get_modal_style_hidden(), {}, None, None, None, None, None, None, None, None, None, "", get_modal_style_hidden())
    
    # Get selected rule data
    selected_rule = selected_rows[0]
    
    # Show modal with rule data
    modal_style = get_modal_style_visible()
    
    return (
        modal_style,
        selected_rule,  # Store original values
        selected_rule.get('rule_id'),
        selected_rule.get('equip_type'),
        selected_rule.get('target'),
        selected_rule.get('title'),
        selected_rule.get('severity', '').lower() if selected_rule.get('severity') else None,  # Convert to lowercase and set default
        selected_rule.get('topic'),
        selected_rule.get('rule_expr'),
        selected_rule.get('description'),
        selected_rule.get('action'),
        "",  # Clear error message
        get_modal_style_hidden()  # Hide error message
    )

# Rule modal close callbacks
@app.callback(
    [Output('rule-modal', 'style', allow_duplicate=True),
     Output('rule-error-message', 'children', allow_duplicate=True),
     Output('rule-error-message', 'style', allow_duplicate=True)],
    [Input('close-rule-modal', 'n_clicks'),
     Input('close-rule-modal-footer', 'n_clicks')],
    prevent_initial_call=True
)
def close_rule_modal(close_header, close_footer):
    return get_modal_style_hidden(), "", get_modal_style_hidden()

# Button state callbacks - separate Save and Recalculate buttons
@app.callback(
    [Output('save-rule-button', 'disabled'),
     Output('save-rule-button', 'style'),
     Output('recalculate-rule-button', 'disabled'),
     Output('recalculate-rule-button', 'style'),
     Output('rule-changes-store', 'data'),
     Output('rule-expr-changed-store', 'data')],
    [Input('edit-title', 'value'),
     Input('edit-severity', 'value'),
     Input('edit-topic', 'value'),
     Input('edit-rule-expr', 'value'),
     Input('edit-description', 'value'),
     Input('edit-action', 'value'),
     Input('save-rule-button', 'n_clicks')],
    [State('original-rule-store', 'data'),
     State('rule-saved-store', 'data')],
    prevent_initial_call=True
)
def update_button_states(title, severity, topic, rule_expr, description, action, save_clicks, original_rule, rule_saved):
    ctx = callback_context
    
    current_values = {
        'title': title,
        'severity': severity,
        'topic': topic,
        'rule_expr': rule_expr,
        'description': description,
        'action': action
    }
    
    has_changes = check_rule_changes(original_rule, current_values)
    
    # Check if specifically the rule expression has changed
    rule_expr_changed = False
    if original_rule and 'rule_expr' in original_rule:
        original_rule_expr = (original_rule.get('rule_expr') or '').strip()
        current_rule_expr = (rule_expr or '').strip()
        rule_expr_changed = original_rule_expr != current_rule_expr
    
    # Save button logic: enable only when rule expression has changed
    if rule_expr_changed:
        save_disabled = False
        save_style = get_save_button_style_enabled()
    else:
        save_disabled = True
        save_style = get_save_button_style_disabled()
    
    # Recalculate button logic: 
    # - Enable initially (when no rule expr changes) 
    # - Disable when rule expr changes until saved
    if rule_expr_changed and not rule_saved:
        recalc_disabled = True
        recalc_style = get_recalculate_button_style_disabled()
    else:
        recalc_disabled = False
        recalc_style = get_recalculate_button_style_enabled()
    
    return save_disabled, save_style, recalc_disabled, recalc_style, has_changes, rule_expr_changed

# Save rule callback (without recalculation)
@app.callback(
    [Output('rule-table', 'rowData', allow_duplicate=True),
     Output('rule-error-message', 'children', allow_duplicate=True),
     Output('rule-error-message', 'style', allow_duplicate=True),
     Output('rules-updated-trigger', 'data', allow_duplicate=True),
     Output('rule-saved-store', 'data')],
    [Input('save-rule-button', 'n_clicks')],
    [State('original-rule-store', 'data'),
     State('edit-title', 'value'),
     State('edit-severity', 'value'),
     State('edit-topic', 'value'),
     State('edit-rule-expr', 'value'),
     State('edit-description', 'value'),
     State('edit-action', 'value'),
     State('rule-expr-changed-store', 'data')],
    prevent_initial_call=True
)
def save_rule_only(n_clicks, original_rule, title, severity, topic, rule_expr, description, action, rule_expr_changed):
    global rules_df
    
    if n_clicks is None or n_clicks == 0 or not original_rule or not rule_expr_changed:
        return rules_df.to_dict('records'), "", get_modal_style_hidden(), 0, False
    
    try:
        rule_id = original_rule['rule_id']
        
        # Prepare rule updates
        rule_updates = {
            'jru_name': title,
            'jru_severity': severity,
            'jru_topic': topic,
            'jru_rule': rule_expr,
            'jru_desc': description,
            'jru_action': action
        }
        
        # Update rule details in database
        db_connection = JediFDDDatabase()
        db_connection.update_rule(rule_id, rule_updates)
        
        # Refresh rules data and update global variable
        updated_rules_df = db_connection.get_all_rules()
        rules_df = updated_rules_df  # Update the global variable
        
        # Create success trigger
        import time
        trigger_value = int(time.time())
        
        return updated_rules_df.to_dict('records'), "", get_modal_style_hidden(), trigger_value, True
        
    except Exception as e:
        print(f"Error saving rule: {str(e)}")
        # Show error message
        error_display = create_error_message_div(str(e), is_system_error=True)
        error_style = get_error_message_style()
        
        return rules_df.to_dict('records'), error_display, error_style, 0, False

# Show recalculate modal callback
@app.callback(
    Output('recalc-modal', 'style'),
    [Input('recalculate-rule-button', 'n_clicks')],
    prevent_initial_call=True
)
def show_recalculate_modal(n_clicks):
    if n_clicks is None or n_clicks == 0:
        return get_modal_style_hidden()
    
    return get_modal_style_visible()

# Close recalculate modal callback
@app.callback(
    Output('recalc-modal', 'style', allow_duplicate=True),
    [Input('close-recalc-modal', 'n_clicks'),
     Input('cancel-recalculate-button', 'n_clicks')],
    prevent_initial_call=True
)
def close_recalculate_modal(close_clicks, cancel_clicks):
    return get_modal_style_hidden()

# Recalculate with date range callback
@app.callback(
    [Output('loading-overlay', 'style'),
     Output('loading-title', 'children'),
     Output('loading-message', 'children'),
     Output('recalc-modal', 'style', allow_duplicate=True),
     Output('fdd-table', 'rowData', allow_duplicate=True),
     Output('rule-error-message', 'children', allow_duplicate=True),
     Output('rule-error-message', 'style', allow_duplicate=True)],
    [Input('confirm-recalculate-button', 'n_clicks')],
    [State('original-rule-store', 'data'),
     State('recalc-date-picker-range', 'start_date'),
     State('recalc-date-picker-range', 'end_date')],
    prevent_initial_call=True
)
def recalculate_rule_with_dates(n_clicks, original_rule, start_date, end_date):
    if n_clicks is None or n_clicks == 0 or not original_rule or not start_date or not end_date:
        return get_loading_style_hidden(), "Processing...", "Please wait.", get_modal_style_hidden(), [], "", get_modal_style_hidden()
    
    try:
        rule_id = original_rule['rule_id']
        equip_type = original_rule['equip_type']
        equipment = original_rule['target']
        
        # Get current rule expression from database (freshly saved)
        db_connection = JediFDDDatabase()
        current_rule = db_connection.get_rule_by_id(rule_id)
        if not current_rule:
            raise Exception("Rule not found in database")
        
        rule_expr = current_rule['rule_expr']
        
        # Show loading
        loading_style = get_loading_style_visible()
        loading_title = "Recalculating rule..."
        loading_message = f"Analyzing data from {start_date} to {end_date}. This may take a few minutes."
        
        # Run recalculation
        print(f"Recalculating rule {rule_id} for date range {start_date} to {end_date}")
        recalc_result = recalculate_rule_and_update_faults(
            rule_id=rule_id,
            rule_expr=rule_expr,
            equip_type=equip_type,
            equipment=equipment,
            start_date=start_date,
            end_date=end_date
        )
        
        if not recalc_result['success']:
            print(f"Recalculation failed: {recalc_result['error']}")
            error_display = create_error_message_div(recalc_result['error'])
            error_style = get_error_message_style()
            
            return get_loading_style_hidden(), "Error", f"Recalculation failed: {recalc_result['error']}", get_modal_style_hidden(), [], error_display, error_style
        
        # Refresh FDD table data if dates match current selection
        updated_fdd_data = []
        # Note: We could get the current date range from the main date picker, but for now just return empty
        # The user can click Apply on the main table to refresh
        
        print(f"Recalculation successful: {recalc_result['fault_periods_count']} fault periods found")
        
        return get_loading_style_hidden(), "Success", "Recalculation completed successfully.", get_modal_style_hidden(), updated_fdd_data, "", get_modal_style_hidden()
        
    except Exception as e:
        print(f"Error in recalculation: {str(e)}")
        error_display = create_error_message_div(str(e), is_system_error=True)
        error_style = get_error_message_style()
        
        return get_loading_style_hidden(), "Error", f"An error occurred: {str(e)}", get_modal_style_hidden(), [], error_display, error_style

# Add Rule Modal callbacks
@app.callback(
    Output('add-rule-modal', 'style'),
    [Input('add-rule-button', 'n_clicks'),
     Input('close-add-rule-modal', 'n_clicks'),
     Input('cancel-add-rule-button', 'n_clicks')],
    prevent_initial_call=True
)
def toggle_add_rule_modal(add_clicks, close_clicks, cancel_clicks):
    """Toggle the add rule modal visibility"""
    ctx = callback_context
    if not ctx.triggered:
        return get_modal_style_hidden()
    
    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if trigger_id == 'add-rule-button':
        return get_modal_style_visible()
    elif trigger_id in ['close-add-rule-modal', 'cancel-add-rule-button']:
        return get_modal_style_hidden()
    
    return get_modal_style_hidden()

# Add Rule form validation callback
@app.callback(
    [Output('save-new-rule-button', 'disabled'),
     Output('save-new-rule-button', 'style'),
     Output('add-rule-valid-store', 'data')],
    [Input('add-equip-type', 'value'),
     Input('add-equipment', 'value'),
     Input('add-rule-expr', 'value'),
     Input('add-description', 'value')],
    prevent_initial_call=True
)
def validate_add_rule_form(equip_type, equipment, rule_expr, description):
    """Validate the add rule form and enable/disable the Save button"""
    # Check if all required fields are filled
    required_fields = [equip_type, equipment, rule_expr, description]
    all_required_filled = all(field and str(field).strip() for field in required_fields)
    
    if all_required_filled:
        return False, get_save_button_style_enabled(), True
    else:
        return True, get_save_button_style_disabled(), False

# Clear form callback
@app.callback(
    [Output('add-equip-type', 'value'),
     Output('add-equipment', 'value'),
     Output('add-title', 'value'),
     Output('add-severity', 'value'),
     Output('add-topic', 'value'),
     Output('add-rule-expr', 'value'),
     Output('add-description', 'value'),
     Output('add-action', 'value'),
     Output('add-rule-error-message', 'children'),
     Output('add-rule-error-message', 'style')],
    [Input('add-rule-modal', 'style')],
    prevent_initial_call=True
)
def clear_add_rule_form(modal_style):
    """Clear the add rule form when modal is opened"""
    if modal_style.get('display') != 'none':
        # Modal is being shown, clear the form
        return '', '', '', 'medium', '', '', '', '', '', {'display': 'none'}
    
    # Modal is being hidden, no change needed
    from dash.exceptions import PreventUpdate
    raise PreventUpdate

# Save new rule callback
@app.callback(
    [Output('add-rule-modal', 'style', allow_duplicate=True),
     Output('rule-table', 'rowData', allow_duplicate=True),
     Output('add-rule-error-message', 'children', allow_duplicate=True),
     Output('add-rule-error-message', 'style', allow_duplicate=True),
     Output('loading-overlay', 'style', allow_duplicate=True),
     Output('loading-title', 'children', allow_duplicate=True),
     Output('loading-message', 'children', allow_duplicate=True)],
    [Input('save-new-rule-button', 'n_clicks')],
    [State('add-equip-type', 'value'),
     State('add-equipment', 'value'),
     State('add-title', 'value'),
     State('add-severity', 'value'),
     State('add-topic', 'value'),
     State('add-rule-expr', 'value'),
     State('add-description', 'value'),
     State('add-action', 'value'),
     State('add-rule-valid-store', 'data')],
    prevent_initial_call=True
)
def save_new_rule(n_clicks, equip_type, equipment, title, severity, topic, rule_expr, description, action, form_valid):
    """Save a new rule to the database"""
    global rules_df
    
    if n_clicks is None or n_clicks == 0 or not form_valid:
        from dash.exceptions import PreventUpdate
        raise PreventUpdate
    
    try:
        # Show loading overlay
        loading_style = get_loading_style_visible()
        loading_title = "Saving new rule..."
        loading_message = "Please wait while we save the new rule to the database."
        
        # Prepare rule data
        rule_data = {
            'jru_jet_name': equip_type.strip(),
            'jru_jeq_name': equipment.strip(),
            'jru_name': title.strip() if title else '',
            'jru_severity': severity or 'medium',
            'jru_topic': topic.strip() if topic else '',
            'jru_rule': rule_expr.strip(),
            'jru_desc': description.strip(),
            'jru_action': action.strip() if action else ''
        }
        
        # Insert new rule into database
        db_connection = JediFDDDatabase()
        new_rule_id = db_connection.insert_new_rule(rule_data)
        
        # Refresh rules data
        updated_rules_df = db_connection.get_all_rules()
        rules_df = updated_rules_df  # Update the global variable
        
        print(f"Successfully created new rule with ID: {new_rule_id}")
        
        # Hide modal, update table, clear error, hide loading
        return (get_modal_style_hidden(), 
                updated_rules_df.to_dict('records'),
                "", 
                {'display': 'none'},
                get_loading_style_hidden(),
                "Processing...",
                "Please wait while we process your request.")
        
    except Exception as e:
        print(f"Error saving new rule: {str(e)}")
        # Show error in modal, keep modal open, hide loading
        error_display = create_error_message_div(str(e), is_system_error=True)
        error_style = get_error_message_style()
        
        return (get_modal_style_visible(),
                rules_df.to_dict('records'),
                error_display,
                error_style,
                get_loading_style_hidden(),
                "Processing...",
                "Please wait while we process your request.")

# Delete Rule Modal callbacks
@app.callback(
    [Output('delete-rule-modal', 'style'),
     Output('delete-rule-info-display', 'children')],
    [Input('delete-rule-button', 'n_clicks')],
    [State('original-rule-store', 'data')],
    prevent_initial_call=True
)
def show_delete_rule_modal(n_clicks, original_rule):
    """Show delete rule confirmation modal"""
    if n_clicks is None or n_clicks == 0 or not original_rule:
        return get_modal_style_hidden(), ""
    
    from utils import create_delete_rule_info_display
    rule_info_display = create_delete_rule_info_display(original_rule)
    
    return get_modal_style_visible(), rule_info_display

@app.callback(
    Output('delete-rule-modal', 'style', allow_duplicate=True),
    [Input('close-delete-modal', 'n_clicks'),
     Input('cancel-delete-rule-button', 'n_clicks')],
    prevent_initial_call=True
)
def close_delete_rule_modal(close_clicks, cancel_clicks):
    """Close delete rule confirmation modal"""
    return get_modal_style_hidden()

@app.callback(
    [Output('delete-rule-modal', 'style', allow_duplicate=True),
     Output('rule-modal', 'style', allow_duplicate=True),
     Output('rule-table', 'rowData', allow_duplicate=True),
     Output('rule-error-message', 'children', allow_duplicate=True),
     Output('rule-error-message', 'style', allow_duplicate=True),
     Output('loading-overlay', 'style', allow_duplicate=True),
     Output('loading-title', 'children', allow_duplicate=True),
     Output('loading-message', 'children', allow_duplicate=True)],
    [Input('confirm-delete-rule-button', 'n_clicks')],
    [State('original-rule-store', 'data')],
    prevent_initial_call=True
)
def confirm_delete_rule(n_clicks, original_rule):
    """Confirm and execute rule deletion"""
    global rules_df
    
    if n_clicks is None or n_clicks == 0 or not original_rule:
        return (get_modal_style_hidden(), get_modal_style_hidden(), 
                rules_df.to_dict('records'), "", {'display': 'none'},
                get_loading_style_hidden(), "Processing...", 
                "Please wait while we process your request.")
    
    try:
        rule_id = original_rule.get('rule_id')
        if not rule_id:
            raise ValueError("Rule ID not found")
        
        # Show loading
        loading_style = get_loading_style_visible()
        loading_title = "Deleting Rule..."
        loading_message = f"Deleting rule {rule_id} and all associated fault data. Please wait..."
        
        # Delete from database
        db_connection = JediFDDDatabase()
        success = db_connection.delete_rule(rule_id)
        
        if not success:
            raise Exception(f"Failed to delete rule {rule_id}")
        
        # Refresh rules data
        updated_rules_df = db_connection.get_all_rules()
        rules_df = updated_rules_df  # Update the global variable
        
        print(f"Successfully deleted rule {rule_id}")
        
        # Hide both modals, update table, clear error, hide loading
        return (get_modal_style_hidden(),
                get_modal_style_hidden(), 
                updated_rules_df.to_dict('records'),
                "", 
                {'display': 'none'},
                get_loading_style_hidden(),
                "Processing...",
                "Please wait while we process your request.")
        
    except Exception as e:
        print(f"Error deleting rule: {str(e)}")
        # Hide delete modal, keep rule modal open, show error, hide loading
        error_display = create_error_message_div(f"Failed to delete rule: {str(e)}", is_system_error=True)
        error_style = get_error_message_style()
        
        return (get_modal_style_hidden(),
                get_modal_style_visible(),
                rules_df.to_dict('records'),
                error_display,
                error_style,
                get_loading_style_hidden(),
                "Processing...",
                "Please wait while we process your request.")

if __name__ == '__main__':
    print("##############################")
    print("Starting FDD Dashboard...")
    print("Available at: http://127.0.0.1:8051")
    print("##############################")
    app.run(debug=True, port=8051)
