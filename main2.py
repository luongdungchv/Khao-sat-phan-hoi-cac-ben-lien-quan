import pandas as pd
import os
import json # Import json to read the config file
from openpyxl.utils import get_column_letter
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
from io import BytesIO
import base64
import sys
import shutil
from pathlib import Path

def create_html_report(df_summary, lecturer_name, output_folder, config):
    """
    Creates an HTML report for a specific lecturer based on the summary DataFrame,
    excluding 'Giảng viên', 'Khoa', and 'Số phiếu' columns.
    The table has corrected, even border styling and includes merged header rows
    for the aspect groups defined in the config.
    """
    # Filter the summary dataframe for the specific lecturer
    lecturer_data = df_summary[df_summary[config['person_alias']] == lecturer_name].copy()

    # Drop the 'Giảng viên', 'Khoa', and 'Số phiếu' columns for the report content
    columns_to_drop = [config['person_alias'], 'Số phiếu']
    if(config['include_faculty'] == 0): columns_to_drop.append(config['faculty_alias'])
    report_data = lecturer_data.drop(columns=columns_to_drop, errors='ignore')

    # --- HTML Structure with Merged Header Rows for Configurable Groups ---
    html_template = """
    <!DOCTYPE html>
    <html lang="vi">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}: {lecturer_name}</title>
        <style>
            @page {{
                size: A4 landscape;
                margin: 0.5cm; /* Smaller margin */
            }}
            body {{ 
                font-family: Arial, sans-serif; 
                font-size: 10px; /* Smaller base font */
                margin: 0.5cm; /* Smaller body margin */
            }}
            h1 {{ 
                color: #333; 
                font-size: 14px; /* Smaller header font */
                margin-bottom: 0.2cm; /* Less space after header */
            }}
            table {{ 
                border-collapse: collapse; /* Essential for even borders */
                width: 100%; 
                table-layout: auto; 
            }}
            th, td {{ 
                padding: 2px; 
                text-align: center; 
                font-size: 9px; 
            }}
            th {{ 
                background-color: #f2f2f2; 
            }}
            /* Style for the top header row containing group names */
            .group-header {{
                font-weight: bold;
                text-align: center;
            }}
        </style>
    </head>
    <body>
        <h1>{title}: {lecturer_name}</h1>
        <table>
            <thead>
                <tr>
                    {top_header_row}
                </tr>
                <tr>
                    {main_header_row}
                </tr>
            </thead>
            <tbody>
                {data_rows}
            </tbody>
        </table>
    </body>
    </html>
    """


    # Get group definitions from config (now an array)
    group_names = {}
    group_indices = {}
    for group_info in config['aspect_groups']:
        group_name_key = group_info['name']
        group_color = group_info['color']
        indices = group_info['indices']
        tc_cols = [f'TC{i}' for i in indices]
        group_names[tuple(tc_cols)] = [group_name_key, group_color]
        group_indices[group_info['key']] = tc_cols # Store by the key for later use

    # Define static columns that come before TCs (excluding 'Số phiếu')
    static_cols = config['groupby_cols'].copy()
    static_cols.remove(config['person_alias'])
    if(config['include_faculty'] == 0): static_cols.remove(config['faculty_alias'])

    # --- Generate the main header row (static + TC + averages, excluding Số phiếu, with config groups) ---
    main_header_cols_html = "".join([f"<th>{col}</th>" for col in static_cols])
    # main_header_cols_html = []
    # Add TC headers and average headers after each group defined in config
    all_tc_and_avg_cols = []
    tc_col_order = [] # To track the order of TC columns
    max_tc_index_from_config = max(max(v['indices']) for v in config['aspect_groups']) # Determine max TC index from config
    for i in range(1, max_tc_index_from_config + 1): # Iterate up to the max index found in config
        tc_col = f'TC{i}'
        
        # Check if this TC index ends a group defined in config
        for group_info in config['aspect_groups']:
            if i in group_info['indices']:
                main_header_cols_html += f"<th style=\"background-color:{group_info['color']}\">{tc_col}</th>"
                all_tc_and_avg_cols.append(tc_col)
                tc_col_order.append(tc_col)
            if i in group_info['indices'] and i == max(group_info['indices']): # If current index is the last in the group
                avg_col_name = f"TB {group_info['key']}" # Use the key from config
                main_header_cols_html += f"<th style=\"background-color:{group_info['color']}\">{avg_col_name}</th>"
                all_tc_and_avg_cols.append(avg_col_name)
                tc_col_order.append(avg_col_name) # Add average column to order tracking after the group

    # Add TB_Chung column
    main_header_cols_html += f"<th>TB_Chung</th>"
    all_tc_and_avg_cols.append('TB_Chung')
    tc_col_order.append('TB_Chung') # Add TB_Chung to order tracking

    main_header_row_html = f"<tr>{main_header_cols_html}</tr>"

    # --- Generate the top header row with merged cells for config groups (excluding Số phiếu) ---
    top_header_parts = []

    # Add static columns (span 2 rows, so only add them once here)
    for col in static_cols:
        top_header_parts.append('<th rowspan="2" style="vertical-align: middle; background-color:white">' + "" + '</th>')

    # Add merged cells for each group defined in config
    for group_cols, group_name in group_names.items():
        col_span = len(group_cols) # Number of TC columns in the group
        # Add 1 for the group's average column (e.g., VĐ1 spans TC1-TC5 + TB VĐ 1)
        col_span += 1
        top_header_parts.append(f'<th style=\"background-color:{group_name[1]}\" colspan="{col_span}">{group_name[0]}</th>')

    # Add the final 'TB_Chung' column (span 2 rows)
    top_header_parts.append('<th rowspan="2" style="vertical-align: middle;"></th>')

    top_header_row_html = f"<tr>{''.join(top_header_parts)}</tr>"

    # Generate the data rows (excluding 'Số phiếu' column)
    data_rows_html = ""
    for _, row in report_data.iterrows(): # Iterate over the report_data which excludes 'Số phiếu'
        row_html = "<tr>" + "".join([f"<td>{val}</td>" for val in row.values]) + "</tr>" # Use row.values which excludes 'Số phiếu'
        data_rows_html += row_html

    faculty_alias = config['faculty_alias']
    person_alias = config['person_alias']

    drop_cols = config['groupby_cols'].copy()
    # drop_cols.remove(faculty_alias)
    drop_cols.append('Số phiếu')

    school_avg_data = df_summary.drop(columns=drop_cols, errors='ignore').mean().round(1)
    school_avg_row = "<tr style='font-weight: bold;'><td>Điểm trung bình Trường</td>"
    # Add empty cells for static columns
    for _ in range(len(static_cols) - 1):
        school_avg_row += "<td></td>"
    # Add average values for TC and TB columns
    for col in all_tc_and_avg_cols:
        if col in school_avg_data.index:
            school_avg_row += f"<td>{school_avg_data[col]}</td>"
    school_avg_row += "</tr>"

    # Calculate department average (from same faculty)
    lecturer_faculty = lecturer_data[faculty_alias].iloc[0] if not lecturer_data.empty else None
    empty_col = ""
    if lecturer_faculty:
        dept_data = df_summary[df_summary[faculty_alias] == lecturer_faculty].drop(columns=drop_cols, errors='ignore').mean().round(1)
        dept_avg_row = "<tr style='font-weight: bold;'><td>Điểm trung bình Bộ môn</td>"
        # Add empty cells for static columns
        for _ in range(len(static_cols) - 1):
            dept_avg_row += "<td></td>"
            empty_col += "<td></td>"
        # Add average values for TC and TB columns
        for col in all_tc_and_avg_cols:
            if col in dept_data.index:
                dept_avg_row += f"<td>{dept_data[col]}</td>"
                empty_col += "<td></td>"
        dept_avg_row += "</tr>"
        empty_col += "</tr>"
    else:
        dept_avg_row = ""

    space = empty_col + empty_col + empty_col + empty_col + empty_col + empty_col

    # Fill the template with the lecturer's name and the generated table parts
    final_html = html_template.format(
        title=config['title'],
        lecturer_name=lecturer_name,
        top_header_row=top_header_row_html,
        main_header_row=main_header_row_html,
        data_rows=data_rows_html + space + dept_avg_row + school_avg_row
    )

    # Sanitize the lecturer name for the filename
    sanitized_name = "".join(c if c not in r'\/:*?"<>|' else '_' for c in lecturer_name)
    sanitized_name = sanitized_name.strip().replace(' ', '_')
    filename_base = sanitized_name[:240]
    html_filename = f"{filename_base}.html"
    html_full_path = os.path.join(output_folder, html_filename)

    # Write the HTML string to the file
    with open(html_full_path, 'w', encoding='utf-8') as f:
        f.write(final_html)

    print(f"  - HTML report (with config groups, without So Phieu) created: {html_full_path}")
    return html_full_path # Return the path for potential PDF conversion


def create_comparison_html(df_summary, lecturer_name, records_html_folder, config, school_avg=4.4):
    """
    Creates an HTML file containing a column chart (using Matplotlib) comparing the lecturer's overall average,
    the faculty's overall average, and the school's overall average.
    The chart is generated as an image and embedded in the HTML.
    Values are displayed with one decimal place.
    """
    # Filter data for the specific lecturer to get their TB_Chung values and faculty
    lecturer_data = df_summary[df_summary[config['person_alias']] == lecturer_name]
    lecturer_faculty = lecturer_data[config['faculty_alias']].iloc[0] if not lecturer_data.empty else "Unknown Faculty"
    # Calculate the lecturer's overall average (average of TB_Chung for this lecturer)
    # lecturer_avg = lecturer_data['TB_Chung'].mean() if not lecturer_data.empty else 0.0
    lecturer_avg = np.average(lecturer_data['TB_Chung'], weights=lecturer_data["Số phiếu"])

    # Calculate the faculty's overall average (average of TB_Chung for the lecturer's faculty)
    faculty_data = df_summary[df_summary[config['faculty_alias']] == lecturer_faculty]
    faculty_avg = faculty_data['TB_Chung'].mean() if not faculty_data.empty else 0.0
    

    # Define chart data
    labels = [config['person_alias'], config['faculty_alias'], 'Trường']
    values = [lecturer_avg, faculty_avg, school_avg]
    # Colors for the bars
    colors = ['#4CAF50', '#2196F3', '#FF9800'] # Green, Blue, Orange
    # Define a title for the chart
    chart_title = f"Điểm đánh giá trung bình trong năm học {config['year']}"

    # --- Generate the chart using Matplotlib ---
    fig, ax = plt.subplots(figsize=(8, 6)) # Adjust figure size as needed for A4 landscape

    # Create the bar chart
    bars = ax.bar(labels, values, color=colors)

    # Add value labels on top of the bars, formatted to 1 decimal place
    for bar, value in zip(bars, values):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{value:.1f}', # Format to 1 decimal place
                ha='center', va='bottom', fontsize=10)

    # Set chart title
    ax.set_title(chart_title, fontsize=14, pad=20)

    # Set Y-axis label and limits
    ax.set_ylabel('Điểm')
    ax.set_ylim(0, 5) # Fixed scale from 0 to 5
    # Set Y-axis ticks and format them to 1 decimal place
    y_ticks = np.arange(0, 5.1, 0.5) # Ticks every 0.5 from 0 to 5
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f'{tick:.1f}' for tick in y_ticks]) # Format tick labels

    # Set X-axis label
    ax.set_xlabel('Nhóm')

    # Add grid for better readability
    ax.grid(axis='y', linestyle='--', alpha=0.7)

    # Adjust layout to prevent clipping
    plt.tight_layout()

    # Save the plot to a BytesIO object
    img_buffer = BytesIO()
    plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight') # Adjust dpi for quality
    img_buffer.seek(0)

    # Encode the image to base64 to embed in HTML
    img_base64 = base64.b64encode(img_buffer.read()).decode('utf-8')
    img_buffer.close()

    # Close the matplotlib figure to free memory
    plt.close(fig)

    # --- HTML Structure with Embedded Image Chart ---
    html_template = """
    <!DOCTYPE html>
    <html lang="vi">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <!-- Set page size to A4 landscape with small margins -->
        <style>
            @page {{
                size: A4 landscape;
                margin: 0.5cm;
            }}
            body {{
                margin: 0.5cm; /* Match the page margin */
                font-family: Arial, sans-serif;
                background-color: white; /* Ensure white background for printing */
            }}
            .chart-container {{
                width: 70%; /* Increased width */
                margin: 2vh auto; /* Add vertical margin and center */
                display: flex;
                flex-direction: column;
                align-items: center; /* Center chart horizontally */
            }}
            .chart-title {{
                font-size: 1.5em; /* Larger font for title */
                font-weight: bold;
                margin-bottom: 10px; /* Space below title */
                color: #333; /* Darker color for title */
                text-align: center; /* Center the title */
            }}
            .chart-image {{
                width: 100%; /* Make image responsive */
                height: auto; /* Maintain aspect ratio */
            }}
        </style>
    </head>
    <body>
        <div class="chart-container">
            <div class="chart-title">{chart_title}</div>
            <img src="data:image/png;base64,{img_base64}" alt="Comparison Chart" class="chart-image" />
        </div>
    </body>
    </html>
    """

    # Sanitize the lecturer name for the filename
    sanitized_name = "".join(c if c not in r'\/:*?"<>|' else '_' for c in lecturer_name)
    sanitized_name = sanitized_name.strip().replace(' ', '_')
    filename_base = sanitized_name[:240]
    html_filename = f"{filename_base}_comparison.html"
    html_full_path = os.path.join(records_html_folder, html_filename)

    # Fill the template with the lecturer's name, chart data, and the base64 image
    final_html = html_template.format(
        lecturer_name=lecturer_name,
        lecturer_faculty=lecturer_faculty,
        school_avg=school_avg,
        chart_title=chart_title,
        img_base64=img_base64
    )

    # Write the HTML string to the file
    with open(html_full_path, 'w', encoding='utf-8') as f:
        f.write(final_html)

    print(f"  - Comparison HTML chart (with embedded image, 1 decimal) created: {html_full_path}")


def process_lecturer_ratings_and_records(config_file_path):
    """
    Reads an Excel file containing student ratings and a config file,
    then outputs processed data based on the configuration.

    Args:
        config_file_path (str): Path to the configuration .json file.
    """
    # --- Read the configuration file ---
    try:
        with open(config_file_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"Configuration loaded successfully from: {config_file_path}")
    except FileNotFoundError:
        print(f"Error: Configuration file not found at: {config_file_path}")
        return
    except json.JSONDecodeError:
        print(f"Error: Configuration file is not a valid JSON: {config_file_path}")
        return

    # --- Get file paths and sheet name from config ---
    input_file_path = config['input_file_path']
    output_file_path = config['output_file_path']
    records_file_path = config['records_file_path']
    records_html_folder = config['records_html_folder']
    sheet_name = config.get('sheet_name', 'Sheet1') # Use 'Sheet1' as default if not specified

    # Read the input Excel file from the specified sheet
    df_input = pd.read_excel(input_file_path, sheet_name=sheet_name)

    # --- Convert column names to strings ---
    df_input.columns = df_input.columns.astype(str)

    # --- Dynamically determine aspect_columns from the input file ---
    # Assuming the input file has columns like 'TC1', 'TC2', ..., 'TC18'
    # Or '1', '2', ..., '18'. We'll check for 'TC' prefix first.
    input_columns = df_input.columns.tolist()
    aspect_columns_with_tc = [col for col in input_columns if col.startswith('TC') and col[2:].isdigit()]
    aspect_columns_without_tc = [col for col in input_columns if col.isdigit()]

    if aspect_columns_with_tc:
        aspect_columns = aspect_columns_with_tc
        print(f"Detected aspect columns with 'TC' prefix: {aspect_columns}")
        # Rename columns internally to remove 'TC' prefix for processing
        tc_column_mapping = {col: col[2:] for col in aspect_columns_with_tc}
        df_input.rename(columns=tc_column_mapping, inplace=True)
        # Update aspect_columns to the internal names (e.g., ['1', '2', ...])
        aspect_columns = [tc_column_mapping[col] for col in aspect_columns_with_tc]
    elif aspect_columns_without_tc:
        aspect_columns = aspect_columns_without_tc
        print(f"Detected aspect columns without 'TC' prefix: {aspect_columns}")
        # No renaming needed if no 'TC' prefix was found
    else:
        print("Error: Could not detect aspect columns (e.g., TC1-TC18 or 1-18) in the input file.")
        return


    # --- Use values from the config ---
    groupby_cols = config['groupby_cols']

    # --- Prepare the output data structure for the summary ---
    agg_dict = {col: 'mean' for col in aspect_columns}
    for col in groupby_cols:
        agg_dict[col] = 'first'

    df_grouped = df_input.groupby(groupby_cols).agg(agg_dict).reset_index(drop=True)
    df_counts = df_input.groupby(groupby_cols).size().reset_index(name='Số phiếu')
    df_output_summary = pd.concat([df_counts, df_grouped[aspect_columns]], axis=1)

    # Rename the aspect columns back to TC1-TC... format for the output
    # This assumes the aspect_columns list now contains the internal names like '1', '2', ...
    aspect_rename_map = {old: f'TC{int(old)}' for old in aspect_columns}
    df_output_summary.rename(columns=aspect_rename_map, inplace=True)

    # Calculate group averages and overall average based on config
    all_tc_cols = [f'TC{int(i)}' for i in aspect_columns] # All TC columns in output format
    df_output_summary['TB_Chung'] = df_output_summary[all_tc_cols].mean(axis=1).round(1)

    # Calculate averages for each group defined in the config (now an array)
    for group_info in config['aspect_groups']:
        indices = group_info['indices']
        tc_cols_in_group = [f'TC{i}' for i in indices]
        avg_col_name = f"TB {group_info['key']}" # Use the key from config
        df_output_summary[avg_col_name] = df_output_summary[tc_cols_in_group].mean(axis=1).round(1)

    # Round individual TC scores
    for i in aspect_columns: # Iterate over the internal names (e.g., '1', '2', ...)
        tc_col = f'TC{int(i)}' # Convert back to output format
        df_output_summary[tc_col] = df_output_summary[tc_col].round(1)

    # Reorder columns for the summary file, using the config to determine group average placement
    final_col_order = groupby_cols + ['Số phiếu'] # Start with groupby cols and Số phiếu
    tc_col_order = [] # Track TC and group average order
    max_tc_index = max(int(col) for col in aspect_columns) # Determine the max TC index to iterate

    for i in range(1, max_tc_index + 1):
        tc_col = f'TC{i}'
        if tc_col in df_output_summary.columns:
            tc_col_order.append(tc_col)
        # Check if this TC index ends a group defined in config (array)
        for group_info in config['aspect_groups']:
            if i in group_info['indices'] and i == max(group_info['indices']): # If current index is the last in the group
                avg_col_name = f"TB {group_info['key']}" # Use the key from config
                if avg_col_name in df_output_summary.columns:
                    tc_col_order.append(avg_col_name)

    # Add TB_Chung column at the end of the TC and group averages
    tc_col_order.append('TB_Chung')

    # Combine the static columns and the ordered TC/group average columns
    final_col_order.extend(tc_col_order)
    df_output_summary = df_output_summary[final_col_order]
    avg_of_weighted_averages_main = 0

    # --- Write the summary file with multiple sheets and weighted averages ---
    with pd.ExcelWriter(output_file_path, engine='openpyxl') as writer:
        # --- Write the main summary sheet (all data) ---
        df_output_summary.to_excel(writer, sheet_name='TongHop', index=False)

        # Calculate weighted averages for the main sheet (all data) - TC1 to TC... only
        total_rates_main = df_output_summary['Số phiếu'].sum()
        weighted_averages_main = {}
        for col in all_tc_cols: # Iterate only over all TC columns
            weighted_sum = (df_output_summary[col] * df_output_summary['Số phiếu']).sum()
            weighted_averages_main[col] = round(weighted_sum / total_rates_main, 1) if total_rates_main != 0 else 0.0

        # Calculate the average of the weighted averages (TC1-TC...) for the main sheet
        avg_of_weighted_averages_main = round(sum(weighted_averages_main.values()) / len(weighted_averages_main), 1) if weighted_averages_main else 0.0

        # Access the main sheet to add weighted averages
        workbook = writer.book
        main_sheet = workbook['TongHop']

        # Determine the row number for the weighted averages (after data rows)
        start_row = len(df_output_summary) + 2 # +1 for header, +1 to get the next empty row

        # Add the label "Trung bình có trọng số (TC1-TC...)" to the first column of the new row
        main_sheet.cell(row=start_row, column=1, value=f"")

        # Find and fill the cells corresponding to the TC1-TC... columns with weighted averages
        for col_idx, col_name in enumerate(df_output_summary.columns):
            if col_name in weighted_averages_main:
                main_sheet.cell(row=start_row, column=col_idx + 1, value=weighted_averages_main[col_name])

        # Determine the row number for the average of weighted averages (after the weighted averages row)
        start_row_avg = start_row + 1

        # Add the label "Trung bình chung (TC1-TC...)" to the first column of the new row
        main_sheet.cell(row=start_row_avg, column=1, value=f"")

        # Fill the cell corresponding to the overall average column (TB_Chung) with the calculated average
        tb_chung_idx = df_output_summary.columns.get_loc('TB_Chung')
        main_sheet.cell(row=start_row_avg, column=tb_chung_idx + 1, value=avg_of_weighted_averages_main)


        # --- Write separate sheets for each faculty and calculate their weighted averages ---
        faculties = df_output_summary[config['faculty_alias']].unique()
        for faculty in faculties:
            # Filter data for the current faculty
            df_faculty = df_output_summary[df_output_summary[config['faculty_alias']] == faculty].copy()

            # Sanitize faculty name for sheet name
            sanitized_faculty_name = "".join(c for c in faculty if c not in r'\/:*?"<>|[]')
            sanitized_faculty_name = sanitized_faculty_name.replace(' ', '_') # Replace spaces
            sanitized_faculty_name = sanitized_faculty_name[:31] # Limit length

            # Write the faculty data to a new sheet
            df_faculty.to_excel(writer, sheet_name=sanitized_faculty_name, index=False)

            # Calculate weighted averages for this faculty - TC1 to TC... only
            total_rates_faculty = df_faculty['Số phiếu'].sum()
            weighted_averages_faculty = {}
            for col in all_tc_cols: # Iterate only over all TC columns
                weighted_sum = (df_faculty[col] * df_faculty['Số phiếu']).sum()
                weighted_averages_faculty[col] = round(weighted_sum / total_rates_faculty, 1) if total_rates_faculty != 0 else 0.0

            # Calculate the average of the weighted averages (TC1-TC...) for the faculty sheet
            avg_of_weighted_averages_faculty = round(sum(weighted_averages_faculty.values()) / len(weighted_averages_faculty), 1) if weighted_averages_faculty else 0.0

            # Access the faculty sheet to add weighted averages
            faculty_sheet = workbook[sanitized_faculty_name]

            # Determine the row number for the weighted averages (after data rows)
            start_row_faculty = len(df_faculty) + 2 # +1 for header, +1 to get the next empty row

            # Add the label "Trung bình có trọng số (TC1-TC...)" to the first column of the new row
            faculty_sheet.cell(row=start_row_faculty, column=1, value=f"Trung bình có trọng số (TC1-TC{max_tc_index})")

            # Find and fill the cells corresponding to the TC1-TC... columns with weighted averages
            for col_idx, col_name in enumerate(df_faculty.columns):
                if col_name in weighted_averages_faculty:
                    faculty_sheet.cell(row=start_row_faculty, column=col_idx + 1, value=weighted_averages_faculty[col_name])

            # Determine the row number for the average of weighted averages (after the weighted averages row)
            start_row_avg_faculty = start_row_faculty + 1

            # Add the label "Trung bình chung (TC1-TC...)" to the first column of the new row
            faculty_sheet.cell(row=start_row_avg_faculty, column=1, value=f"Trung bình chung (TC1-TC{max_tc_index})")

            # Fill the cell corresponding to the overall average column (TB_Chung) with the calculated average
            tb_chung_idx_faculty = df_faculty.columns.get_loc('TB_Chung')
            faculty_sheet.cell(row=start_row_avg_faculty, column=tb_chung_idx_faculty + 1, value=avg_of_weighted_averages_faculty)


    print(f"Summary file saved successfully to: {output_file_path}")

    # --- Prepare the output data structure for the records (from the summary) ---
    # Group the *summary* data by lecturer
    lecturer_groups_summary = df_output_summary.groupby(config['person_alias'])

    # --- Write the records file with multiple sheets and adjusted column widths ---
    with pd.ExcelWriter(records_file_path, engine='openpyxl') as writer:
        for lecturer_name, group_data in lecturer_groups_summary:
            # Sanitize the lecturer name to be a valid Excel sheet name
            # This is the name used for creating the sheet
            sanitized_name = "".join(c for c in lecturer_name if c not in r'\/:*?"<>|[]')
            sanitized_name = sanitized_name.replace(' ', '_') # Replace spaces
            sanitized_name = sanitized_name[:31] # Limit length

            # Write the lecturer's summary data to a new sheet using the sanitized name
            group_data.to_excel(writer, sheet_name=sanitized_name, index=False)

            # Access the openpyxl workbook and worksheet to adjust column widths
            # Use the SAME sanitized_name used for creating the sheet
            workbook = writer.book
            if (sanitized_name not in workbook.worksheets): continue
            # The worksheet name is sanitized_name (with underscores)
            worksheet = workbook[sanitized_name] # Now the sheet name should be valid and match the created sheet

            # Iterate through columns and set width based on content
            for column in worksheet.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)

                for cell in column:
                    try:
                        # Convert cell value to string explicitly and handle potential issues
                        cell_str = str(cell.value) if cell.value is not None else ""
                        cell_len = len(cell_str)
                        if cell_len > max_length:
                            max_length = cell_len
                    except (TypeError, AttributeError):
                        # If conversion fails (e.g., for complex objects), skip this cell
                        # or set a default length if needed. For most data types, str() works.
                        # Here, we just pass and ignore the problematic cell for width calculation.
                        pass

                # Adjust the column width, add a small buffer (e.g., +2)
                # Set a minimum width to ensure readability
                adjusted_width = max(max_length + 2, 10)
                worksheet.column_dimensions[column_letter].width = adjusted_width

    print(f"Records XLSX file saved successfully to: {records_file_path}")

    # --- Create the records HTML folder if it doesn't exist ---
    os.makedirs(records_html_folder, exist_ok=True)

    # --- Write the HTML reports and comparison charts for each lecturer ---
    lecturers = df_output_summary[config['person_alias']].unique()
    for lecturer_name in lecturers:
        # Sanitize the lecturer name for filenames
        sanitized_name = "".join(c if c not in r'\/:*?"<>|' else '_' for c in lecturer_name)
        sanitized_name = sanitized_name.strip().replace(' ', '_')
        filename_base = sanitized_name[:240]

        # --- Save individual HTML file (with config groups, even border styling and merged headers, excluding So Phieu) ---
        create_html_report(df_output_summary, lecturer_name, records_html_folder, config)

        # --- Save individual Comparison HTML chart file ---
        create_comparison_html(df_output_summary, lecturer_name, records_html_folder, config, avg_of_weighted_averages_main)

    print(f"Records HTML folder '{records_html_folder}' created and populated successfully.")


# --- Example usage ---
config_file = sys.argv[1] # Path to your configuration file

# Call the function with the config file path only

folder_path = [Path("./records_html"), Path("./pdf_records")]
for path in folder_path:
    if path.exists() and path.is_dir():
        try:
            shutil.rmtree(path)
            print(f"✅ Successfully deleted: {path}")
        except PermissionError as e:
            print(f"❌ Permission denied: {e}")
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
    else:
        print(f"⚠️ Folder does not exist: {path}")


process_lecturer_ratings_and_records(config_file)

# The sheet name is now read from the config file as well.
# process_lecturer_ratings_and_records(config_file) # Sheet name defaults to 'Sheet1' if not in config