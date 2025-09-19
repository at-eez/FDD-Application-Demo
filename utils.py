from dash import html, dcc, Input, Output, State, callback_context
import pandas as pd
import pendulum
import dash_ag_grid as dag
import dash_ag_grid as dag
import pendulum
import plotly.graph_objects as go
import pandas as pd
import re

def Header(app):
    return html.Div([
        get_header(app), 
        html.Br([]), 
        get_menu()
    ], style={'margin-bottom': '20px'})

def get_header(app):
    header = html.Div(
        [
            html.Div(
                [
                    html.Div([
                        html.H2("FDD Analytics Dashboard", 
                               style={
                                   'color': '#2c3e50',
                                   'margin': '0',
                                   'font-weight': '600'
                               }),
                        html.P("Fault Detection & Diagnosis System", 
                              style={
                                  'color': '#7f8c8d',
                                  'margin': '5px 0 0 0',
                                  'font-size': '14px'
                              })
                    ], style={'flex': '1'}),
                    html.Div([
                        html.A(
                            html.Button(
                                "System Status", 
                                id="status-button",
                                style={
                                    'background-color': '#27ae60',
                                    'color': 'white',
                                    'border': 'none',
                                    'padding': '8px 16px',
                                    'border-radius': '4px',
                                    'font-size': '12px',
                                    'margin-right': '10px'
                                }
                            ),
                            href="#",
                        ),
                        html.A(
                            html.Button(
                                "Documentation", 
                                id="docs-button",
                                style={
                                    'background-color': '#3498db',
                                    'color': 'white',
                                    'border': 'none',
                                    'padding': '8px 16px',
                                    'border-radius': '4px',
                                    'font-size': '12px'
                                }
                            ),
                            href="#",
                        ),
                    ], style={'display': 'flex', 'align-items': 'center'})
                ],
                style={
                    'display': 'flex',
                    'justify-content': 'space-between',
                    'align-items': 'center',
                    'padding': '15px 20px',
                    'background-color': '#ecf0f1',
                    'border-bottom': '2px solid #bdc3c7'
                }
            )
        ],
        style={'margin-bottom': '0'}
    )
    return header

def get_menu():
    menu = html.Div(
        [
            dcc.Link(
                "FDD Overview",
                href="#overview",
                className="tab-link",
                style={
                    'padding': '12px 20px',
                    'background-color': '#34495e',
                    'color': 'white',
                    'text-decoration': 'none',
                    'border-right': '1px solid #2c3e50',
                    'font-size': '14px',
                    'font-weight': '500'
                }
            ),
            dcc.Link(
                "Rule Table",
                href="#analysis",
                className="tab-link",
                style={
                    'padding': '12px 20px',
                    'background-color': '#34495e',
                    'color': 'white',
                    'text-decoration': 'none',
                    'border-right': '1px solid #2c3e50',
                    'font-size': '14px',
                    'font-weight': '500'
                }
            ),
            dcc.Link(
                "Visualization",
                href="#visualization",
                className="tab-link",
                style={
                    'padding': '12px 20px',
                    'background-color': '#34495e',
                    'color': 'white',
                    'text-decoration': 'none',
                    'border-right': '1px solid #2c3e50',
                    'font-size': '14px',
                    'font-weight': '500'
                }
            ),
            dcc.Link(
                "Settings",
                href="#settings",
                className="tab-link",
                style={
                    'padding': '12px 20px',
                    'background-color': '#34495e',
                    'color': 'white',
                    'text-decoration': 'none',
                    'font-size': '14px',
                    'font-weight': '500'
                }
            ),
        ],
        style={
            'display': 'flex',
            'background-color': '#34495e',
            'box-shadow': '0 2px 4px rgba(0,0,0,0.1)'
        }
    )
    return menu

def create_top_controls():
    """Create top controls layout with date picker"""
    return html.Div([
        html.Div([
            html.Div([
                html.Label("Time Range", 
                          style={
                              'font-weight': '600',
                              'color': '#2c3e50',
                              'margin-bottom': '8px',
                              'display': 'block',
                              'font-size': '14px'
                          }),
                html.Div([
                    dcc.DatePickerRange(
                        id='date-picker-range',
                        start_date=pendulum.now('Asia/Hong_Kong').subtract(months=1).start_of('month').date(),
                        end_date=pendulum.now('Asia/Hong_Kong').subtract(months=1).end_of('month').date(),
                        display_format='YYYY-MM-DD',
                        style={
                            'width': '100%',
                            'font-size': '13px'
                        },
                        className='custom-date-picker'
                    ),
                    html.Button(
                        'Apply',
                        id='confirm-date-button',
                        n_clicks=0,
                        style={
                            'background-color': '#3498db',
                            'color': 'white',
                            'border': 'none',
                            'padding': '6px 12px',
                            'border-radius': '4px',
                            'cursor': 'pointer',
                            'font-size': '15px',
                            'font-weight': '500',
                            'margin-left': '8px',
                            'height': '36px',
                            'min-width': '60px',
                            'transition': 'all 0.3s ease'
                        }
                    )
                ], style={
                    'display': 'flex',
                    'align-items': 'center',
                    'gap': '0px'
                })
            ], style={
                'background-color': 'white',
                'padding': '15px 20px',
                'border-radius': '6px',
                'box-shadow': '0 1px 3px rgba(0,0,0,0.1)',
                'border': '1px solid #e1e8ed'
            })
        ], style={
            'position': 'absolute',
            'top': '6px',
            'right': '30px',
            'z-index': '1000',
            'min-width': '280px'
        })
    ], id='top-controls-section', style={
        'position': 'relative',
        'height': '0px'
    })

def create_table_layout(summary):
    """Create FDD overview table layout"""
    return html.Div([
        html.Div([
            html.H3("FDD Overview", 
                   style={
                       'color': '#2c3e50',
                       'margin-bottom': '15px',
                       'font-weight': '600'
                   }),
            html.P("Select a date range and click 'Apply' to view FDD analysis results. Click on any equipment row to view detailed analysis",
                  style={
                      'color': '#7f8c8d',
                      'margin-bottom': '20px',
                      'font-size': '14px'
                  }),
            dag.AgGrid(
                id='fdd-table',
                rowData=[],  # Start with empty data
                columnDefs=[
                    {"headerName": "Index", "field": "index", "width": 20, "pinned": "left"}
                ] + [
                    {
                        "headerName": i.replace('_', ' ').title(), 
                        "field": i, 
                        "sortable": True, 
                        "filter": True,
                        "resizable": True
                    } 
                    for i in ['rule_id', 'equip_type', 'target', 'title', 'severity', 'topic', 
                             'duration', 'consecutive_violations']
                ],
                defaultColDef={
                    "sortable": True,
                    "filter": True,
                    "resizable": True,
                    "minWidth": 100
                },
                dashGridOptions={
                    "rowSelection": "single",
                    "animateRows": True,
                    "headerHeight": 50,
                    "rowHeight": 40,
                    "domLayout": "normal"
                },
                style={"height": "750px", "width": "100%"},
                className="ag-theme-alpine",
                csvExportParams={
                    "fileName": "fdd_overview.csv"
                }
            )
        ], style=get_card_style())
    ], id='fdd-overview-section')

def create_rule_table_layout(rules_df):
    """Create rule table layout"""
    return html.Div([
        html.Div([
            # Header section with title and Add Rule button
            html.Div([
                html.Div([
                    html.H3("FDD Rules Configuration", 
                           style={
                               'color': '#2c3e50',
                               'margin-bottom': '5px',
                               'font-weight': '600'
                           }),
                    html.P("Fault detection and diagnosis rules used by the system. Click on any rule to view details.",
                          style={
                              'color': '#7f8c8d',
                              'margin-bottom': '0px',
                              'font-size': '14px'
                          })
                ], style={'flex': '1'}),
                html.Div([
                    html.Button("Add Rule", 
                               id="add-rule-button",
                               style={
                                   'background-color': '#27ae60',
                                   'color': 'white',
                                   'border': 'none',
                                   'padding': '10px 20px',
                                   'border-radius': '4px',
                                   'cursor': 'pointer',
                                   'font-size': '14px',
                                   'font-weight': '500'
                               })
                ], style={'display': 'flex', 'align-items': 'center'})
            ], style={
                'display': 'flex',
                'justify-content': 'space-between',
                'align-items': 'flex-start',
                'margin-bottom': '20px'
            }),
            dag.AgGrid(
                id='rule-table',
                rowData=rules_df.to_dict('records'),
                columnDefs=[
                    {
                        "headerName": i.replace('_', ' ').title(),
                        "field": i,
                        "sortable": True,
                        "filter": True,
                        "resizable": True,
                        "minWidth": 120
                    }
                    for i in rules_df.columns
                ],
                defaultColDef={
                    "sortable": True,
                    "filter": True,
                    "resizable": True,
                    "minWidth": 100
                },
                dashGridOptions={
                    "rowSelection": "single",
                    "animateRows": True,
                    "headerHeight": 50,
                    "rowHeight": 40,
                    "domLayout": "normal"
                },
                style={"height": "700px", "width": "100%"},
                className="ag-theme-alpine"
            )
        ], style=get_card_style()),
        
        # Modal for rule details
        html.Div([
            html.Div([
                html.Div([
                    # Modal header
                    html.Div([
                        html.H4("Rule Details", 
                               style={'margin': '0', 'color': '#2c3e50', 'font-weight': '600'}),
                        html.Button("×", 
                                   id="close-rule-modal", 
                                   style={
                                       'background': 'none',
                                       'border': 'none',
                                       'font-size': '24px',
                                       'color': '#7f8c8d',
                                       'cursor': 'pointer',
                                       'padding': '0',
                                       'width': '30px',
                                       'height': '30px'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'space-between',
                        'align-items': 'center',
                        'padding': '20px 25px',
                        'border-bottom': '1px solid #ecf0f1'
                    }),
                    
                    # Modal body
                    html.Div([
                        # Rule Information Section
                        html.Div([
                            html.H5("Rule Information", 
                                   style={'color': '#34495e', 'margin-bottom': '15px', 'font-weight': '600'}),
                            html.Div(id='rule-info-content'),
                            
                            # Error message display
                            html.Div(id='rule-error-message', 
                                    style={'display': 'none', 'margin-bottom': '15px'}),
                            
                            # Editable fields
                            html.Div([
                                # Rule ID (read-only)
                                html.Div([
                                    html.Label("Rule ID", style=get_label_style()),
                                    dcc.Input(
                                        id='edit-rule-id',
                                        type='number',
                                        disabled=True,
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px',
                                            'background-color': '#f8f9fa'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Equipment Type (read-only)
                                html.Div([
                                    html.Label("Equipment Type", style=get_label_style()),
                                    dcc.Input(
                                        id='edit-equip-type',
                                        type='text',
                                        disabled=True,
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px',
                                            'background-color': '#f8f9fa'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Equipment Name (read-only)
                                html.Div([
                                    html.Label("Equipment Name", style=get_label_style()),
                                    dcc.Input(
                                        id='edit-equipment',
                                        type='text',
                                        disabled=True,
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px',
                                            'background-color': '#f8f9fa'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Title (editable)
                                html.Div([
                                    html.Label("Title", style=get_label_style()),
                                    dcc.Input(
                                        id='edit-title',
                                        type='text',
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Severity (editable)
                                html.Div([
                                    html.Label("Severity", style=get_label_style()),
                                    dcc.Dropdown(
                                        id='edit-severity',
                                        options=[
                                            {'label': 'Low', 'value': 'low'},
                                            {'label': 'Medium', 'value': 'medium'},
                                            {'label': 'High', 'value': 'high'}
                                        ],
                                        style={'border-radius': '4px'}
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Topic (editable)
                                html.Div([
                                    html.Label("Topic", style=get_label_style()),
                                    dcc.Input(
                                        id='edit-topic',
                                        type='text',
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Rule Expression (editable)
                                html.Div([
                                    html.Label("Rule Expression", style=get_label_style()),
                                    dcc.Textarea(
                                        id='edit-rule-expr',
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px',
                                            'height': '100px',
                                            'font-family': 'monospace'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Description (editable)
                                html.Div([
                                    html.Label("Description", style=get_label_style()),
                                    dcc.Textarea(
                                        id='edit-description',
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px',
                                            'height': '80px'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                                # Action (editable)
                                html.Div([
                                    html.Label("Action", style=get_label_style()),
                                    dcc.Textarea(
                                        id='edit-action',
                                        style={
                                            'width': '100%',
                                            'padding': '8px',
                                            'border': '1px solid #ddd',
                                            'border-radius': '4px',
                                            'height': '80px'
                                        }
                                    )
                                ], style={'margin-bottom': '15px'}),
                                
                            ], id='rule-edit-fields', style={'margin-top': '20px'})
                        ], style={'margin-bottom': '25px'}),
                    ], style={'padding': '25px'}),
                    
                    # Modal footer
                    html.Div([
                        html.Div([
                            html.Button("Delete Rule", 
                                       id="delete-rule-button",
                                       style={
                                           'background-color': '#e74c3c',
                                           'color': 'white',
                                           'border': 'none',
                                           'padding': '10px 20px',
                                           'border-radius': '4px',
                                           'cursor': 'pointer',
                                           'font-size': '14px'
                                       })
                        ], style={'flex': '1', 'text-align': 'left'}),
                        html.Div([
                            html.Button("Save", 
                                       id="save-rule-button",
                                       disabled=True,
                                       style={
                                           'background-color': '#95a5a6',
                                           'color': 'white',
                                           'border': 'none',
                                           'padding': '10px 20px',
                                           'border-radius': '4px',
                                           'cursor': 'not-allowed',
                                           'font-size': '14px',
                                           'margin-right': '10px'
                                       }),
                            html.Button("Recalculate", 
                                       id="recalculate-rule-button",
                                       disabled=False,
                                       style={
                                           'background-color': '#e74c3c',
                                           'color': 'white',
                                           'border': 'none',
                                           'padding': '10px 20px',
                                           'border-radius': '4px',
                                           'cursor': 'pointer',
                                           'font-size': '14px',
                                           'margin-right': '10px'
                                       }),
                            html.Button("Close", 
                                       id="close-rule-modal-footer",
                                       style={
                                           'background-color': '#95a5a6',
                                           'color': 'white',
                                           'border': 'none',
                                           'padding': '10px 20px',
                                           'border-radius': '4px',
                                           'cursor': 'pointer',
                                           'font-size': '14px'
                                       })
                        ], style={'display': 'flex'})
                    ], style={
                        'display': 'flex',
                        'justify-content': 'space-between',
                        'align-items': 'center',
                        'padding': '20px 25px',
                        'border-top': '1px solid #ecf0f1'
                    })
                ], style={
                    'background-color': 'white',
                    'border-radius': '8px',
                    'box-shadow': '0 10px 30px rgba(0,0,0,0.3)',
                    'max-width': '800px',
                    'width': '90%',
                    'max-height': '80vh',
                    'overflow-y': 'auto'
                })
            ], style={
                'position': 'fixed',
                'top': '0',
                'left': '0',
                'width': '100%',
                'height': '100%',
                'background-color': 'rgba(0,0,0,0.5)',
                'display': 'flex',
                'justify-content': 'center',
                'align-items': 'center',
                'z-index': '9999'
            })
        ], id='rule-modal', style={'display': 'none'}),
        
        # Recalculate Date Range Modal
        html.Div([
            html.Div([
                html.Div([
                    # Modal header
                    html.Div([
                        html.H4("Recalculate Rule", 
                               style={'margin': '0', 'color': '#2c3e50', 'font-weight': '600'}),
                        html.Button("×", 
                                   id="close-recalc-modal", 
                                   style={
                                       'background': 'none',
                                       'border': 'none',
                                       'font-size': '24px',
                                       'color': '#7f8c8d',
                                       'cursor': 'pointer',
                                       'padding': '0',
                                       'width': '30px',
                                       'height': '30px'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'space-between',
                        'align-items': 'center',
                        'padding': '20px 25px',
                        'border-bottom': '1px solid #ecf0f1'
                    }),
                    
                    # Modal body
                    html.Div([
                        html.P("Select the date range for recalculating fault detection results:", 
                              style={
                                  'color': '#2c3e50',
                                  'margin-bottom': '20px',
                                  'font-size': '14px'
                              }),
                        
                        html.Div([
                            html.Label("Date Range", style=get_label_style()),
                            dcc.DatePickerRange(
                                id='recalc-date-picker-range',
                                start_date=(pendulum.now('Asia/Hong_Kong').subtract(days=7)).date(),
                                end_date=pendulum.now('Asia/Hong_Kong').date(),
                                display_format='YYYY-MM-DD',
                                style={
                                    'width': '100%',
                                    'font-size': '13px'
                                },
                                className='custom-date-picker'
                            )
                        ], style={'margin-bottom': '20px'})
                    ], style={'padding': '25px'}),
                    
                    # Modal footer
                    html.Div([
                        html.Button("Confirm Recalculate", 
                                   id="confirm-recalculate-button",
                                   style={
                                       'background-color': '#e74c3c',
                                       'color': 'white',
                                       'border': 'none',
                                       'padding': '10px 20px',
                                       'border-radius': '4px',
                                       'cursor': 'pointer',
                                       'font-size': '14px',
                                       'margin-right': '10px'
                                   }),
                        html.Button("Cancel", 
                                   id="cancel-recalculate-button",
                                   style={
                                       'background-color': '#95a5a6',
                                       'color': 'white',
                                       'border': 'none',
                                       'padding': '10px 20px',
                                       'border-radius': '4px',
                                       'cursor': 'pointer',
                                       'font-size': '14px'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'flex-end',
                        'padding': '20px 25px',
                        'border-top': '1px solid #ecf0f1'
                    })
                ], style={
                    'background-color': 'white',
                    'border-radius': '8px',
                    'box-shadow': '0 10px 30px rgba(0,0,0,0.3)',
                    'max-width': '600px',
                    'width': '90%',
                    'max-height': '80vh',
                    'overflow-y': 'auto'
                })
            ], style={
                'position': 'fixed',
                'top': '0',
                'left': '0',
                'width': '100%',
                'height': '100%',
                'background-color': 'rgba(0,0,0,0.5)',
                'display': 'flex',
                'justify-content': 'center',
                'align-items': 'center',
                'z-index': '10000'
            })
        ], id='recalc-modal', style={'display': 'none'}),
        
        # Delete Rule Confirmation Modal
        html.Div([
            html.Div([
                html.Div([
                    # Modal header
                    html.Div([
                        html.H4("Confirm Rule Deletion", 
                               style={'margin': '0', 'color': '#e74c3c', 'font-weight': '600'}),
                        html.Button("×", 
                                   id="close-delete-modal", 
                                   style={
                                       'background': 'none',
                                       'border': 'none',
                                       'font-size': '24px',
                                       'color': '#7f8c8d',
                                       'cursor': 'pointer',
                                       'padding': '0',
                                       'width': '30px',
                                       'height': '30px',
                                       'border-radius': '50%',
                                       'display': 'flex',
                                       'align-items': 'center',
                                       'justify-content': 'center'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'space-between',
                        'align-items': 'center',
                        'padding': '20px 25px',
                        'border-bottom': '1px solid #ecf0f1'
                    }),
                    
                    # Modal body
                    html.Div([
                        html.Div([
                            html.I(className="fas fa-exclamation-triangle", 
                                   style={'color': '#e74c3c', 'font-size': '24px', 'margin-right': '15px'}),
                            html.Span("Warning: This action cannot be undone!", 
                                     style={'color': '#e74c3c', 'font-weight': '600', 'font-size': '16px'})
                        ], style={'margin-bottom': '20px', 'display': 'flex', 'align-items': 'center'}),
                        
                        html.P("You are about to permanently delete this rule and all its associated fault data:",
                               style={'margin-bottom': '15px', 'color': '#2c3e50'}),
                        
                        html.Div(id='delete-rule-info-display', 
                                style={
                                    'background-color': '#f8f9fa',
                                    'padding': '15px',
                                    'border-radius': '4px',
                                    'border': '1px solid #dee2e6',
                                    'margin-bottom': '20px'
                                }),
                        
                        html.P("This will remove:",
                               style={'margin-bottom': '10px', 'color': '#2c3e50', 'font-weight': '600'}),
                        html.Ul([
                            html.Li("The rule definition from the system"),
                            html.Li("All historical fault periods detected by this rule"),
                            html.Li("All related analysis data")
                        ], style={'color': '#7f8c8d', 'margin-left': '20px'})
                    ], style={'padding': '25px'}),
                    
                    # Modal footer
                    html.Div([
                        html.Button("Confirm Delete", 
                                   id="confirm-delete-rule-button",
                                   style={
                                       'background-color': '#e74c3c',
                                       'color': 'white',
                                       'border': 'none',
                                       'padding': '10px 20px',
                                       'border-radius': '4px',
                                       'cursor': 'pointer',
                                       'font-size': '14px',
                                       'margin-right': '10px',
                                       'font-weight': '600'
                                   }),
                        html.Button("Cancel", 
                                   id="cancel-delete-rule-button",
                                   style={
                                       'background-color': '#95a5a6',
                                       'color': 'white',
                                       'border': 'none',
                                       'padding': '10px 20px',
                                       'border-radius': '4px',
                                       'cursor': 'pointer',
                                       'font-size': '14px'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'flex-end',
                        'padding': '20px 25px',
                        'border-top': '1px solid #ecf0f1'
                    })
                ], style={
                    'background-color': 'white',
                    'border-radius': '8px',
                    'box-shadow': '0 10px 30px rgba(0,0,0,0.3)',
                    'max-width': '500px',
                    'width': '90%',
                    'max-height': '80vh',
                    'overflow-y': 'auto'
                })
            ], style={
                'position': 'fixed',
                'top': '0',
                'left': '0',
                'width': '100%',
                'height': '100%',
                'background-color': 'rgba(0,0,0,0.5)',
                'display': 'flex',
                'justify-content': 'center',
                'align-items': 'center',
                'z-index': '10000'
            })
        ], id='delete-rule-modal', style={'display': 'none'}),
        
        # Add Rule Modal
        html.Div([
            html.Div([
                html.Div([
                    # Modal header
                    html.Div([
                        html.H4("Add New Rule", 
                               style={'margin': '0', 'color': '#2c3e50', 'font-weight': '600'}),
                        html.Button("×", 
                                   id="close-add-rule-modal", 
                                   style={
                                       'background': 'none',
                                       'border': 'none',
                                       'font-size': '24px',
                                       'color': '#7f8c8d',
                                       'cursor': 'pointer',
                                       'padding': '0',
                                       'width': '30px',
                                       'height': '30px'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'space-between',
                        'align-items': 'center',
                        'padding': '20px 25px',
                        'border-bottom': '1px solid #ecf0f1'
                    }),
                    
                    # Modal body
                    html.Div([
                        html.P("Create a new FDD rule by filling in the required information below:", 
                              style={
                                  'color': '#2c3e50',
                                  'margin-bottom': '20px',
                                  'font-size': '14px'
                              }),
                        
                        # Error message display for add rule
                        html.Div(id='add-rule-error-message', 
                                style={'display': 'none', 'margin-bottom': '15px'}),
                        
                        # Add rule form fields
                        html.Div([
                            # Equipment Type (required)
                            html.Div([
                                html.Label([
                                    "Equipment Type ", 
                                    html.Span("*", style={'color': '#e74c3c'})
                                ], style=get_label_style()),
                                dcc.Input(
                                    id='add-equip-type',
                                    type='text',
                                    placeholder='e.g., CH, PQM',
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Equipment Name (required)
                            html.Div([
                                html.Label([
                                    "Equipment Name ", 
                                    html.Span("*", style={'color': '#e74c3c'})
                                ], style=get_label_style()),
                                dcc.Input(
                                    id='add-equipment',
                                    type='text',
                                    placeholder='e.g., WCC_01A, WCC_02',
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Title (optional)
                            html.Div([
                                html.Label("Title", style=get_label_style()),
                                dcc.Input(
                                    id='add-title',
                                    type='text',
                                    placeholder='Brief title for the rule',
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Severity (optional, dropdown)
                            html.Div([
                                html.Label("Severity", style=get_label_style()),
                                dcc.Dropdown(
                                    id='add-severity',
                                    options=[
                                        {'label': 'Low', 'value': 'low'},
                                        {'label': 'Medium', 'value': 'medium'},
                                        {'label': 'High', 'value': 'high'}
                                    ],
                                    value='medium',  # Default value
                                    style={'border-radius': '4px'}
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Topic (optional)
                            html.Div([
                                html.Label("Topic", style=get_label_style()),
                                dcc.Input(
                                    id='add-topic',
                                    type='text',
                                    placeholder='Rule category or topic',
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Rule Expression (required)
                            html.Div([
                                html.Label([
                                    "Rule Expression ", 
                                    html.Span("*", style={'color': '#e74c3c'})
                                ], style=get_label_style()),
                                dcc.Textarea(
                                    id='add-rule-expr',
                                    placeholder="e.g., (df['point1'] > 50) & (df['point2'] < 20)",
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px',
                                        'height': '100px',
                                        'font-family': 'monospace'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Description (required)
                            html.Div([
                                html.Label([
                                    "Description ", 
                                    html.Span("*", style={'color': '#e74c3c'})
                                ], style=get_label_style()),
                                dcc.Textarea(
                                    id='add-description',
                                    placeholder='Detailed description of what this rule detects',
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px',
                                        'height': '80px'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                            # Action (optional)
                            html.Div([
                                html.Label("Action", style=get_label_style()),
                                dcc.Textarea(
                                    id='add-action',
                                    placeholder='Recommended action when this fault is detected',
                                    style={
                                        'width': '100%',
                                        'padding': '8px',
                                        'border': '1px solid #ddd',
                                        'border-radius': '4px',
                                        'height': '80px'
                                    }
                                )
                            ], style={'margin-bottom': '15px'}),
                            
                        ])
                    ], style={'padding': '25px', 'max-height': '60vh', 'overflow-y': 'auto'}),
                    
                    # Modal footer
                    html.Div([
                        html.Button("Save Rule", 
                                   id="save-new-rule-button",
                                   disabled=True,
                                   style=get_save_button_style_disabled()),
                        html.Button("Cancel", 
                                   id="cancel-add-rule-button",
                                   style={
                                       'background-color': '#95a5a6',
                                       'color': 'white',
                                       'border': 'none',
                                       'padding': '10px 20px',
                                       'border-radius': '4px',
                                       'cursor': 'pointer',
                                       'font-size': '14px'
                                   })
                    ], style={
                        'display': 'flex',
                        'justify-content': 'flex-end',
                        'padding': '20px 25px',
                        'border-top': '1px solid #ecf0f1'
                    })
                ], style={
                    'background-color': 'white',
                    'border-radius': '8px',
                    'box-shadow': '0 10px 30px rgba(0,0,0,0.3)',
                    'max-width': '650px',
                    'width': '90%',
                    'max-height': '90vh',
                    'overflow-y': 'auto'
                })
            ], style={
                'position': 'fixed',
                'top': '0',
                'left': '0',
                'width': '100%',
                'height': '100%',
                'background-color': 'rgba(0,0,0,0.5)',
                'display': 'flex',
                'justify-content': 'center',
                'align-items': 'center',
                'z-index': '10000'
            })
        ], id='add-rule-modal', style={'display': 'none'}),
        
        # Loading overlay
        html.Div([
            html.Div([
                html.Div(className="spinner"),
                html.H4(id="loading-title", children="Processing...", 
                       style={'margin-top': '20px', 'color': 'white', 'text-align': 'center'}),
                html.P(id="loading-message", children="Please wait while we process your request.", 
                      style={'color': '#ecf0f1', 'text-align': 'center'})
            ], style={
                'position': 'absolute',
                'top': '50%',
                'left': '50%',
                'transform': 'translate(-50%, -50%)',
                'text-align': 'center'
            })
        ], id='loading-overlay', style={
            'display': 'none',
            'position': 'fixed',
            'top': '0',
            'left': '0',
            'width': '100%',
            'height': '100%',
            'background-color': 'rgba(0,0,0,0.8)',
            'z-index': '10000'
        }),
        
        # Store components for tracking original rule values
        dcc.Store(id='original-rule-store'),
        dcc.Store(id='rule-changes-store', data=False),
        dcc.Store(id='rule-expr-changed-store', data=False),
        dcc.Store(id='rule-saved-store', data=False),
        # Store component for tracking add rule form validation
        dcc.Store(id='add-rule-valid-store', data=False)
    ], id='rule-table-section', style={'display': 'none'})

def create_visualization_layout(available_rules, available_equipment, available_equip_types):
    """Create visualization layout with FDD info and charts"""
    return html.Div([
        # FDD Information Panel
        html.Div([
            html.H3("FDD Analysis Details", 
                   style={
                       'color': '#2c3e50',
                       'margin-bottom': '20px',
                       'font-weight': '600'
                   }),
            html.Div(id='fdd-info-display', children=[
                html.Div("Select an item from the FDD Overview table to view details", 
                        style={
                            'text-align': 'center', 
                            'padding': '20px',
                            'color': '#7f8c8d',
                            'font-style': 'italic'
                        })
            ])
        ], style=get_card_style()),
        
        # Charts Section
        html.Div([
            # Timeline Chart
            html.Div([
                html.H4("Fault Detection Timeline", style=get_chart_title_style()),
                dcc.Graph(
                    id='timeline-graph',
                    style={'height': '350px'},
                    config={'displayModeBar': True, 'displaylogo': False}
                )
            ], style=get_card_style()),
            
            # Point Data Charts - will be dynamically populated
            html.Div(id='point-data-charts', children=[])
        ])
    ], id='visualization-section', style={'display': 'none'})

def get_card_style():
    """Get standard card styling"""
    return {
        'background-color': 'white',
        'padding': '25px',
        'border-radius': '8px',
        'box-shadow': '0 2px 10px rgba(0,0,0,0.1)',
        'margin': '20px'
    }

def get_label_style():
    """Get standard label styling"""
    return {
        'font-weight': '500',
        'color': '#34495e',
        'margin-bottom': '8px',
        'display': 'block'
    }

def get_chart_title_style():
    """Get standard chart title styling"""
    return {
        'color': '#2c3e50',
        'margin-bottom': '15px',
        'font-weight': '600'
    }

def get_app_style():
    """Get main application styling"""
    return {
        'background-color': '#f5f6fa',
        'min-height': '100vh',
        'font-family': 'Arial, Helvetica, sans-serif'
    }

def get_app_css():
    """Return CSS styles for the application"""
    return """
    .spinner {
        border: 4px solid #f3f3f3;
        border-top: 4px solid #3498db;
        border-radius: 50%;
        width: 50px;
        height: 50px;
        animation: spin 1s linear infinite;
        margin: 0 auto;
    }
    
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    """

def get_app_index_string():
    """Return the complete index string with CSS for the Dash app"""
    return '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
''' + get_app_css() + '''
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

def get_apply_button_default_style():
    """Get default Apply button style"""
    return {
        'background-color': '#3498db',
        'color': 'white',
        'border': 'none',
        'padding': '6px 12px',
        'border-radius': '4px',
        'cursor': 'pointer',
        'font-size': '14px',
        'font-weight': 'bold',
        'margin-left': '2px',
        'height': '36px',
        'min-width': '60px',
        'transition': 'all 0.3s ease'
    }

def get_apply_button_clicked_style():
    """Get clicked Apply button style"""
    return {
        'background-color': '#95a5a6',
        'color': '#ecf0f1',
        'border': 'none',
        'padding': '6px 12px',
        'border-radius': '4px',
        'cursor': 'pointer',
        'font-size': '14px',
        'font-weight': 'bold',
        'margin-left': '2px',
        'height': '36px',
        'min-width': '60px',
        'transition': 'all 0.3s ease',
        'opacity': '0.8'
    }

# Helper functions
def parse_date_to_hkt(date_input, time_str):
    """Parse date input to HKT pendulum object"""
    if isinstance(date_input, str):
        return pendulum.parse(f"{date_input}T{time_str}", tz="Asia/Hong_Kong")
    else:
        return pendulum.parse(f"{date_input.strftime('%Y-%m-%d')}T{time_str}", tz="Asia/Hong_Kong")

def create_empty_figures():
    """Create empty figures for initial load"""
    empty_fig = go.Figure()
    empty_fig.update_layout(
        title="Select equipment and rule, then click 'Apply time range' to view data",
        plot_bgcolor='white', paper_bgcolor='white',
        font={'color': '#2c3e50', 'size': 12}
    )
    return empty_fig, []

def create_no_data_figures(rule_id, equipment):
    """Create figures when no matching records found"""
    fig = go.Figure()
    fig.update_layout(
        title=f"No violation data found for rule {rule_id} on equipment '{equipment}'",
        annotations=[{
            'text': f'No violation data found for rule {rule_id} on equipment "{equipment}"',
            'xref': 'paper', 'yref': 'paper', 'x': 0.5, 'y': 0.5,
            'showarrow': False, 'font': {'size': 16}
        }],
        plot_bgcolor='white', paper_bgcolor='white',
        font={'color': "#2c4150", 'size': 12}
    )
    return fig, []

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

# Styling functions for FDD info display
def get_fdd_info_item_style():
    """Get standard styling for FDD info display items"""
    return {'margin-bottom': '10px'}

def get_fdd_info_label_style():
    """Get styling for FDD info labels"""
    return {'color': '#2c3e50'}

def get_fdd_info_value_style():
    """Get styling for FDD info values"""
    return {'color': '#34495e'}

def get_fdd_info_code_style():
    """Get styling for FDD info code blocks"""
    return {
        'background-color': '#f8f9fa',
        'padding': '8px',
        'border-radius': '4px',
        'color': '#e83e8c',
        'font-family': 'monospace',
        'font-size': '13px'
    }

def get_fdd_info_error_style():
    """Get styling for FDD info error messages"""
    return {'color': '#e74c3c', 'text-align': 'center', 'padding': '20px'}

def get_fdd_info_placeholder_style():
    """Get styling for FDD info placeholder text"""
    return {
        'text-align': 'center', 
        'padding': '20px',
        'color': '#7f8c8d',
        'font-style': 'italic'
    }

# Chart creation functions
def create_timeline_figure(df, fdd_result, rule_info, equipment):
    """Create timeline figure showing fault periods"""
    import plotly.express as px
    import plotly.graph_objects as go
    
    fig = go.Figure()
    
    # Get time range from data
    start_time = df.index.min()
    end_time = df.index.max()
    
    # Parse violation ranges from fdd_result
    violation_periods = []
    if fdd_result.get('true_ranges'):
        for range_item in fdd_result['true_ranges']:
            try:
                # Handle both tuple format and string format
                if isinstance(range_item, tuple) and len(range_item) == 2:
                    start_str, end_str = range_item
                elif isinstance(range_item, str) and '_' in range_item:
                    start_str, end_str = range_item.split('_')
                else:
                    print(f"Unknown range format: {range_item}")
                    continue
                    
                # Convert to pandas datetime and then to timezone-aware
                range_start = pd.to_datetime(start_str).tz_localize('Asia/Hong_Kong')
                range_end = pd.to_datetime(end_str).tz_localize('Asia/Hong_Kong')
                violation_periods.append((range_start, range_end))
            except Exception as e:
                print(f"Error parsing range {range_item}: {e}")
                continue
    
    # Create timeline data
    timeline_data = []
    
    # Add normal periods (entire timeline)
    timeline_data.append({
        'Task': 'Status',
        'Start': start_time,
        'Finish': end_time,
        'Type': 'Normal',
        'Resource': 'Normal Operation'
    })
    
    # Add violation periods
    for start, end in violation_periods:
        timeline_data.append({
            'Task': 'Status',
            'Start': start,
            'Finish': end,
            'Type': 'Abnormal',
            'Resource': 'Fault Detected'
        })
    
    if timeline_data:
        df_timeline = pd.DataFrame(timeline_data)
        fig = px.timeline(
            df_timeline,
            x_start="Start",
            x_end="Finish",
            y="Task",
            color="Type",
            color_discrete_map={"Abnormal": "#eb5869", "Normal": "#3fe085"}
        )
        
        fig.update_layout(
            title=f"Fault Timeline - {equipment} - Rule {rule_info['rule_id']}: {rule_info['title']}",
            xaxis_title="Time (HKT)",
            yaxis_title="Status",
            plot_bgcolor='white',
            paper_bgcolor='white',
            font={'color': '#2c3e50', 'size': 12},
            height=300,
            showlegend=True
        )
        # Set explicit x-axis range to match data range and ensure alignment
        fig.update_xaxes(
            range=[start_time, end_time],
            gridcolor='#ecf0f1',
            tickformat='%Y-%m-%d %H:%M',
            nticks=10
        )
        fig.update_yaxes(gridcolor='#ecf0f1')
    else:
        fig.update_layout(
            title=f"Fault Timeline - {equipment} - Rule {rule_info['rule_id']}: {rule_info['title']}",
            xaxis_title="Time (HKT)",
            yaxis_title="Status",
            plot_bgcolor='white',
            paper_bgcolor='white',
            font={'color': '#2c3e50', 'size': 12}
        )
    
    return fig

def create_point_charts(df, point_names, fdd_result, equipment, rule_info):
    """Create charts for each point mentioned in the rule"""
    import plotly.graph_objects as go
    from dash import html, dcc
    
    charts = []
    
    # Get time range from data to ensure alignment with timeline chart
    start_time = df.index.min()
    end_time = df.index.max()
    
    # Parse violation ranges for overlaying
    violation_periods = []
    if fdd_result.get('true_ranges'):
        for range_item in fdd_result['true_ranges']:
            try:
                # Handle both tuple format and string format
                if isinstance(range_item, tuple) and len(range_item) == 2:
                    start_str, end_str = range_item
                elif isinstance(range_item, str) and '_' in range_item:
                    start_str, end_str = range_item.split('_')
                else:
                    print(f"Unknown range format: {range_item}")
                    continue
                    
                range_start = pd.to_datetime(start_str).tz_localize('Asia/Hong_Kong')
                range_end = pd.to_datetime(end_str).tz_localize('Asia/Hong_Kong')
                violation_periods.append((range_start, range_end))
            except Exception as e:
                print(f"Error parsing range {range_item}: {e}")
                continue
    
    for point_name in point_names:
        if point_name in df.columns:
            # Create figure for this point
            fig = go.Figure()
            
            # Add the main data line
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df[point_name],
                    mode='lines',
                    name=f'{point_name}',
                    line={'color': '#3498db', 'width': 2}
                )
            )
            
            # Add violation period overlays
            for start, end in violation_periods:
                fig.add_vrect(
                    x0=start, x1=end,
                    fillcolor="rgba(235, 88, 105, 0.2)",
                    layer="below",
                    line_width=0,
                )
            
            fig.update_layout(
                title=f"Data for {point_name} - {equipment}",
                xaxis_title="Time (HKT)",
                yaxis_title="Value",
                plot_bgcolor='white',
                paper_bgcolor='white',
                font={'color': '#2c3e50', 'size': 12},
                height=350,
                hovermode="x unified"
            )
            # Set explicit x-axis range to match timeline chart and ensure alignment
            fig.update_xaxes(
                range=[start_time, end_time],
                gridcolor='#ecf0f1',
                tickformat='%Y-%m-%d %H:%M',
                nticks=10
            )
            fig.update_yaxes(gridcolor='#ecf0f1')
            
            # Wrap in a div with card styling
            chart_div = html.Div([
                html.H4(f"Point: {point_name}", style=get_point_chart_title_style()),
                dcc.Graph(
                    figure=fig,
                    config={'displayModeBar': True, 'displaylogo': False}
                )
            ], style=get_point_chart_container_style())
            
            charts.append(chart_div)
        else:
            # Point not found in data
            no_data_div = html.Div([
                html.H4(f"Point: {point_name}", style=get_point_chart_title_style()),
                html.P(f"No data available for point '{point_name}' in the selected time range.",
                      style=get_point_chart_no_data_style())
            ], style=get_point_chart_container_style())
            
            charts.append(no_data_div)
    
    if not charts:
        # No points found
        charts.append(html.Div([
            html.P("No point data available for visualization.",
                  style=get_point_chart_empty_style())
        ], style=get_point_chart_container_style()))
    
    return charts

def get_point_chart_title_style():
    """Get styling for point chart titles"""
    return {
        'color': '#2c3e50',
        'margin-bottom': '15px',
        'font-weight': '600'
    }

def get_point_chart_container_style():
    """Get styling for point chart containers"""
    return {
        'background-color': 'white',
        'padding': '25px',
        'border-radius': '8px',
        'box-shadow': '0 2px 10px rgba(0,0,0,0.1)',
        'margin': '20px'
    }

def get_point_chart_no_data_style():
    """Get styling for point chart no data messages"""
    return {
        'color': '#e74c3c',
        'font-style': 'italic',
        'text-align': 'center',
        'padding': '50px'
    }

def get_point_chart_empty_style():
    """Get styling for empty point chart messages"""
    return {
        'color': '#7f8c8d',
        'text-align': 'center',
        'padding': '50px',
        'font-size': '16px'
    }

def create_fdd_info_display(rule_id, equipment, equip_type, rule_info):
    """Create FDD info display HTML structure"""
    from dash import html
    
    return html.Div([
        html.Div([
            html.Div([
                html.Strong("Equip Type: ", style=get_fdd_info_label_style()),
                html.Span(f"{equip_type}", style=get_fdd_info_value_style())
            ], style=get_fdd_info_item_style()),
            html.Div([
                html.Strong("Equipment: ", style=get_fdd_info_label_style()),
                html.Span(f"{equipment}", style=get_fdd_info_value_style())
            ], style=get_fdd_info_item_style()),
            html.Div([
                html.Strong("Rule ID: ", style=get_fdd_info_label_style()),
                html.Span(str(rule_id), style=get_fdd_info_value_style())
            ], style=get_fdd_info_item_style()),
            html.Div([
                html.Strong("Rule Title: ", style=get_fdd_info_label_style()),
                html.Span(rule_info['title'], style=get_fdd_info_value_style())
            ], style=get_fdd_info_item_style()),
            html.Div([
                html.Strong("Description: ", style=get_fdd_info_label_style()),
                html.Span(rule_info['description'], style=get_fdd_info_value_style())
            ], style=get_fdd_info_item_style()),
            html.Div([
                html.Strong("Rule Expression: ", style=get_fdd_info_label_style()),
                html.Code(rule_info['rule_expr'], style=get_fdd_info_code_style())
            ], style=get_fdd_info_item_style())
        ])
    ])

# UI Callback registration functions
def register_navigation_callback(app):
    """Register navigation callback"""
    @app.callback(
        [Output('fdd-overview-section', 'style'),
         Output('rule-table-section', 'style'),
         Output('visualization-section', 'style'),
         Output('top-controls-section', 'style')],
        [Input('url', 'hash')]
    )
    def display_page(hash_value):
        top_controls_base_style = {
            'position': 'relative',
            'height': '0px'
        }
        
        if hash_value == '#analysis':
            # Hide top controls on rule table page
            top_controls_style = dict(top_controls_base_style)
            top_controls_style['display'] = 'none'
            return {'display': 'none'}, {'display': 'block'}, {'display': 'none'}, top_controls_style
        elif hash_value == '#visualization':
            # Show visualization page with top controls
            return {'display': 'none'}, {'display': 'none'}, {'display': 'block'}, top_controls_base_style
        elif hash_value == '#overview':
            # Show FDD overview page with top controls
            return {'display': 'block'}, {'display': 'none'}, {'display': 'none'}, top_controls_base_style
        else:
            # Default view - show FDD overview with top controls
            return {'display': 'block'}, {'display': 'none'}, {'display': 'none'}, top_controls_base_style

def register_apply_button_callback(app):
    """Register apply button visual state callback"""
    @app.callback(
        Output('confirm-date-button', 'style'),
        [Input('confirm-date-button', 'n_clicks'),
         Input('date-picker-range', 'start_date'),
         Input('date-picker-range', 'end_date')],
        prevent_initial_call=False
    )
    def update_apply_button_style(n_clicks, start_date, end_date):
        if not callback_context.triggered:
            return get_apply_button_default_style()
        
        trigger_id = callback_context.triggered[0]['prop_id'].split('.')[0]
        
        # If button was clicked, show clicked state
        if trigger_id == 'confirm-date-button' and n_clicks and n_clicks > 0:
            return get_apply_button_clicked_style()
        
        # If date picker was changed, revert to default state
        elif trigger_id in ['date-picker-range']:
            return get_apply_button_default_style()
        
        return get_apply_button_default_style()

def register_table_dropdown_sync_callback(app, available_rules, available_equipment, available_equip_types):
    """Register table and dropdown synchronization callback - placeholder"""
    # This function is kept for compatibility but doesn't register any callbacks
    # to avoid circular dependencies. Table-dropdown sync is handled in main app.
    pass

def register_rule_modal_callbacks(app):
    """Register rule modal callbacks - now handled in main fdd_dash.py"""
    pass

def check_rule_changes(original_rule, current_values):
    """
    Check if rule values have changed from original
    
    Args:
        original_rule (dict): Original rule data
        current_values (dict): Current form values
        
    Returns:
        bool: True if changes detected, False otherwise
    """
    if not original_rule or not current_values:
        return False
    
    # Fields to check for changes (excluding read-only fields)
    editable_fields = {
        'title': 'title',
        'severity': 'severity', 
        'topic': 'topic',
        'rule_expr': 'rule_expr',
        'description': 'description',
        'action': 'action'
    }
    
    for form_field, original_field in editable_fields.items():
        if form_field in current_values and original_field in original_rule:
            current_val = current_values[form_field] or ""
            original_val = original_rule[original_field] or ""
            
            # Special handling for severity - normalize to lowercase for comparison
            if form_field == 'severity':
                current_val = str(current_val).strip().lower()
                original_val = str(original_val).strip().lower()
            else:
                current_val = str(current_val).strip()
                original_val = str(original_val).strip()
            
            if current_val != original_val:
                return True
    
    return False

def create_main_layout(app, rules_df, available_rules, available_equipment, available_equip_types):
    """Create the main application layout"""
    return html.Div([
        Header(app),
        create_top_controls(),
        dcc.Location(id='url', refresh=False),
        dcc.Store(id='selected-rule-store'),  # Store for selected rule from table
        dcc.Store(id='rules-updated-trigger', data=0),  # Store to trigger updates when rules change
        create_table_layout(None),
        create_rule_table_layout(rules_df),
        create_visualization_layout(available_rules, available_equipment, available_equip_types)
    ], style=get_app_style())

def get_modal_style_visible():
    """Return style for visible modal"""
    return {
        'position': 'fixed',
        'top': '0',
        'left': '0',
        'width': '100%',
        'height': '100%',
        'background-color': 'rgba(0,0,0,0.5)',
        'display': 'flex',
        'justify-content': 'center',
        'align-items': 'center',
        'z-index': '9999'
    }

def get_modal_style_hidden():
    """Return style for hidden modal"""
    return {'display': 'none'}

def get_loading_style_visible():
    """Return style for visible loading overlay"""
    return {
        'display': 'block',
        'position': 'fixed',
        'top': '0',
        'left': '0',
        'width': '100%',
        'height': '100%',
        'background-color': 'rgba(0,0,0,0.8)',
        'z-index': '10000'
    }

def get_loading_style_hidden():
    """Return style for hidden loading overlay"""
    return {'display': 'none'}

def get_button_style_enabled(color='#27ae60'):
    """Return style for enabled button"""
    return {
        'background-color': color,
        'color': 'white',
        'border': 'none',
        'padding': '10px 20px',
        'border-radius': '4px',
        'cursor': 'pointer',
        'font-size': '14px',
        'margin-right': '10px'
    }

def get_button_style_disabled():
    """Return style for disabled button"""
    return {
        'background-color': '#95a5a6',
        'color': 'white',
        'border': 'none',
        'padding': '10px 20px',
        'border-radius': '4px',
        'cursor': 'not-allowed',
        'font-size': '14px',
        'margin-right': '10px'
    }

def get_error_message_style():
    """Return style for error message display"""
    return {
        'display': 'block',
        'background-color': '#f8d7da',
        'border': '1px solid #f5c6cb',
        'border-radius': '4px',
        'padding': '10px',
        'margin-bottom': '15px'
    }

def create_error_message_div(error_msg, is_system_error=False):
    """Create error message div with appropriate styling"""
    if is_system_error:
        return html.Div([
            html.Strong("System Error: ", style={'color': '#e74c3c'}),
            html.Span(error_msg, style={'color': '#2c3e50'})
        ])
    else:
        return html.Div([
            html.Strong("Error: ", style={'color': '#e74c3c'}),
            html.Span(error_msg, style={'color': '#2c3e50'})
        ])

def get_save_button_style_enabled():
    """Return style for enabled Save button"""
    return {
        'background-color': '#27ae60',
        'color': 'white',
        'border': 'none',
        'padding': '10px 20px',
        'border-radius': '4px',
        'cursor': 'pointer',
        'font-size': '14px',
        'margin-right': '10px'
    }

def get_save_button_style_disabled():
    """Return style for disabled Save button"""
    return {
        'background-color': '#95a5a6',
        'color': 'white',
        'border': 'none',
        'padding': '10px 20px',
        'border-radius': '4px',
        'cursor': 'not-allowed',
        'font-size': '14px',
        'margin-right': '10px'
    }

def get_recalculate_button_style_enabled():
    """Return style for enabled Recalculate button"""
    return {
        'background-color': "#1F7299",
        'color': 'white',
        'border': 'none',
        'padding': '10px 20px',
        'border-radius': '4px',
        'cursor': 'pointer',
        'font-size': '14px',
        'margin-right': '10px'
    }

def get_recalculate_button_style_disabled():
    """Return style for disabled Recalculate button"""
    return {
        'background-color': '#95a5a6',
        'color': 'white',
        'border': 'none',
        'padding': '10px 20px',
        'border-radius': '4px',
        'cursor': 'not-allowed',
        'font-size': '14px',
        'margin-right': '10px'
    }


def create_delete_rule_info_display(rule_info):
    """Create delete rule info display HTML structure"""
    return html.Div([
        html.Div([
            html.Span("Rule ID: ", style={'font-weight': 'bold', 'color': '#2c3e50'}),
            html.Span(str(rule_info.get('rule_id', 'N/A')), style={'color': '#34495e'})
        ], style={'margin-bottom': '8px'}),
        
        html.Div([
            html.Span("Equipment: ", style={'font-weight': 'bold', 'color': '#2c3e50'}),
            html.Span(f"{rule_info.get('equip_type', 'N/A')} / {rule_info.get('target', 'N/A')}", 
                     style={'color': '#34495e'})
        ], style={'margin-bottom': '8px'}),
        
        html.Div([
            html.Span("Title: ", style={'font-weight': 'bold', 'color': '#2c3e50'}),
            html.Span(str(rule_info.get('title', 'N/A')), style={'color': '#34495e'})
        ], style={'margin-bottom': '8px'}),
        
        html.Div([
            html.Span("Severity: ", style={'font-weight': 'bold', 'color': '#2c3e50'}),
            html.Span(str(rule_info.get('severity', 'N/A')).title(), 
                     style={'color': "#ef2929" if rule_info.get('severity', '').lower() == 'high' else '#f39c12' if rule_info.get('severity', '').lower() == 'medium' else '#27ae60'})
        ])
    ])


def register_table_selection_callback(app):
    """Register callback for FDD table row selection to navigate to visualization"""
    @app.callback(
        [Output('url', 'hash'),
         Output('selected-rule-store', 'data')],
        [Input('fdd-table', 'selectedRows')],
        prevent_initial_call=True
    )
    def handle_table_selection(selected_rows):
        if not selected_rows or len(selected_rows) == 0:
            return '#overview', None
        
        # Get the selected row data
        selected_row = selected_rows[0]
        
        # Extract the relevant data for visualization
        equip_type = selected_row.get('equip_type')
        equipment = selected_row.get('target')
        rule_id = selected_row.get('rule_id')
        
        # Store the selected data for visualization
        stored_data = {
            'rule_id': rule_id,
            'equipment': equipment,
            'equip_type': equip_type
        }
        
        return '#visualization', stored_data
