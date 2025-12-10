import pandas as pd
import os
from openpyxl.utils import get_column_letter
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
from io import BytesIO
import base64

def create_html_report(df_summary, lecturer_name, output_folder):
    """
    Creates an HTML report for a specific lecturer based on the summary DataFrame,
    excluding 'Giảng viên', 'Khoa', and 'Số phiếu' columns.
    The table has corrected, even border styling and includes merged header rows
    for the new aspect groups (VĐ1, VĐ2, VĐ3, VĐ4).
    """
    # Filter the summary dataframe for the specific lecturer
    lecturer_data = df_summary[df_summary['Giảng viên'] == lecturer_name].copy()

    # Drop the 'Giảng viên', 'Khoa', and 'Số phiếu' columns for the report content
    columns_to_drop = ['Giảng viên', 'Khoa', 'Số phiếu']
    report_data = lecturer_data.drop(columns=columns_to_drop, errors='ignore')

    # --- HTML Structure with Merged Header Rows for New Groups ---
    html_template = """
    <!DOCTYPE html>
    <html lang="vi">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Kết quả góp ý của sinh viên đối với giảng viên: {lecturer_name}</title>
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
        <h1>KẾT QUẢ GÓP Ý CỦA SINH VIÊN ĐỐI VỚI GIẢNG VIÊN: {lecturer_name}</h1>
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

    # Define the NEW groups and their columns
    group1_cols = [f'TC{i}' for i in range(1, 6)]  # TC1-TC5
    group2_cols = [f'TC{i}' for i in range(6, 13)] # TC6-TC12
    group3_cols = [f'TC{i}' for i in range(13, 17)] # TC13-TC16
    group4_cols = [f'TC{i}' for i in range(17, 19)] # TC17-TC18
    group_names = {
        tuple(group1_cols): "VĐ1: Hoạt động giảng dạy",
        tuple(group2_cols): "VĐ2: Nội dung giảng dạy",
        tuple(group3_cols): "VĐ3: Kiểm tra và đánh giá",
        tuple(group4_cols): "VĐ4: Đánh giá chung"
    }
    
    # Define static columns that come before TCs (excluding 'Số phiếu')
    static_cols = ['Năm học', 'Học kỳ', 'Mã LHP', 'Tên học phần']
    colors = {
        "normal" : "#b6dee8",
        "VĐ1: Hoạt động giảng dạy" : "#d8e4bd",
        "VĐ3: Kiểm tra và đánh giá" : "#fcd5b4",
        "VĐ2: Nội dung giảng dạy" : "#e5dfec",
        "VĐ4: Đánh giá chung" : "#ffa5a5",
        "tb" : "#948a54"
    }

    # --- Generate the main header row (static + TC + averages, excluding Số phiếu, with new groups) ---
    main_header_cols_html = "".join([f"<th style='background-color: #b6dee8'>{col}</th>" for col in static_cols])
    
    # Add TC headers and average headers after each NEW group
    all_tc_and_avg_cols = []
    for i in range(1, 19):
        tc_col = f'TC{i}'
        color = ""
        if(i <= 5): color = "#d8e4bd"
        elif(i <= 12): color = "#e5dfec"
        elif(i <= 16): color = "#fcd5b4"
        elif(i <= 18): color = "#ffa5a5"
        main_header_cols_html += f"<th style='background-color:{color}'>{tc_col}</th>"
        all_tc_and_avg_cols.append(tc_col)
        if i == 5: # After TC5, add TB VĐ 1
            main_header_cols_html += f"<th style='background-color: #d8e4bd'>TB VĐ 1</th>"
            all_tc_and_avg_cols.append('TB VĐ 1')
        elif i == 12: # After TC12, add TB VĐ 2
            main_header_cols_html += f"<th style='background-color: #e5dfec'>TB VĐ 2</th>"
            all_tc_and_avg_cols.append('TB VĐ 2')
        elif i == 16: # After TC16, add TB VĐ 3
            main_header_cols_html += f"<th style='background-color: #fcd5b4'>TB VĐ 3</th>"
            all_tc_and_avg_cols.append('TB VĐ 3')
        elif i == 18: # After TC18, add TB VĐ 4
            main_header_cols_html += f"<th style='background-color: #ffa5a5'>TB VĐ 4</th>"
            all_tc_and_avg_cols.append('TB VĐ 4')
    
    main_header_cols_html += f"<th style='background-color: #948a54'></th>"
    all_tc_and_avg_cols.append('TB_Chung')
    
    main_header_row_html = f"<tr>{main_header_cols_html}</tr>"

    # --- Generate the top header row with merged cells for NEW groups (excluding Số phiếu) ---
    top_header_parts = []
    
    # Add static columns (span 2 rows, so only add them once here)
    for col in static_cols:
        top_header_parts.append('<td class="group-header" rowspan="2" style="vertical-align: middle;">''</td>')
    
    # Add merged cells for each NEW group
    
    for group_cols, group_name in group_names.items():
        col_span = len(group_cols) # Number of TC columns in the group
        # Add 1 for the group's average column (e.g., VĐ1 spans TC1-TC5 + TB VĐ 1)
        col_span += 1
        top_header_parts.append(f'<th class="group-header" colspan="{col_span}" style="background-color: {colors[group_name]}">{group_name}</th>')
    
    # Add the final 'TB_Chung' column (span 2 rows)
    top_header_parts.append('<th class="group-header" rowspan="2" style="vertical-align: middle; padding-top:15px; background-color: #948a54">TB_Chung</th>')
    
    top_header_row_html = f"<tr>{''.join(top_header_parts)}</tr>"

    # Generate the data rows (excluding 'Số phiếu' column)
    data_rows_html = ""
    for _, row in report_data.iterrows(): # Iterate over the report_data which excludes 'Số phiếu'
        row_html = "<tr>" + "".join([f"<td>{val}</td>" for val in row.values]) + "</tr>" # Use row.values which excludes 'Số phiếu'
        data_rows_html += row_html

    # Fill the template with the lecturer's name and the generated table parts
    final_html = html_template.format(
        lecturer_name=lecturer_name,
        top_header_row=top_header_row_html,
        main_header_row=main_header_row_html,
        data_rows=data_rows_html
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

    print(f"  - HTML report (with new groups, without So Phieu) created: {html_full_path}")
    return html_full_path # Return the path for potential PDF conversion


def create_comparison_html(df_summary, lecturer_name, records_html_folder, school_avg=4.4):
    """
    Creates an HTML file containing a column chart (using Matplotlib) comparing the lecturer's overall average,
    the faculty's overall average, and the school's overall average.
    The chart is generated as an image and embedded in the HTML.
    Values are displayed with one decimal place.
    """
    # Filter data for the specific lecturer to get their TB_Chung values and faculty
    lecturer_data = df_summary[df_summary['Giảng viên'] == lecturer_name]
    lecturer_faculty = lecturer_data['Khoa'].iloc[0] if not lecturer_data.empty else "Unknown Faculty"
    
    # Calculate the lecturer's overall average (average of TB_Chung for this lecturer)
    lecturer_avg = lecturer_data['TB_Chung'].mean() if not lecturer_data.empty else 0.0

    # Calculate the faculty's overall average (average of TB_Chung for the lecturer's faculty)
    faculty_data = df_summary[df_summary['Khoa'] == lecturer_faculty]
    faculty_avg = faculty_data['TB_Chung'].mean() if not faculty_data.empty else 0.0

    # Define chart data
    labels = ["Giảng viên", "Khoa", "Trường"]
    values = [lecturer_avg, faculty_avg, school_avg]
    # Colors for the bars
    colors = ["#4CAF50", "#2196F3", "#FF9800"] # Green, Blue, Orange
    # Define a title for the chart
    chart_title = "Điểm đánh giá trung bình trong năm học 2024 - 2025"

    # --- Generate the chart using Matplotlib ---
    fig, ax = plt.subplots(figsize=(8, 6)) # Adjust figure size as needed for A4 landscape

    # Create the bar chart
    bars = ax.bar(labels, values, color=colors, width=0.3)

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
    ax.set_xlabel('')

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
        chart_title='',
        img_base64=img_base64
    )

    # Write the HTML string to the file
    with open(html_full_path, 'w', encoding='utf-8') as f:
        f.write(final_html)

    print(f"  - Comparison HTML chart (with embedded image, 1 decimal) created: {html_full_path}")


def process_lecturer_ratings_and_records(input_file_path, output_file_path, records_file_path, records_html_folder, sheet_name='Final_TH'):
    """
    Reads an Excel file containing student ratings and outputs:
    1. An aggregated summary for each lecturer per teaching unit (XLSX).
       This file now includes a main sheet and separate sheets for each faculty,
       with weighted averages (TC1-TC18 only) and the average of these weighted averages added to each sheet.
       Group averages are now calculated for 4 groups: VĐ1 (1-5), VĐ2 (6-12), VĐ3 (13-16), VĐ4 (17-18).
    2. A single Excel file 'records.xlsx' with sheets for each lecturer's summary records,
       with column widths adjusted to fit the content.
    3. A folder 'records_html' containing HTML files for each lecturer's summary records,
       with even table borders and merged header rows for the new aspect groups, excluding 'Số phiếu'.
    4. A folder 'records_html' also containing comparison HTML charts for each lecturer.
    The group average columns are renamed from TB_Nhóm_X to TB VĐ X.
    The sheet name to load from the input file is configurable.

    Args:
        input_file_path (str): Path to the input .xlsx file.
        output_file_path (str): Path for the output summary .xlsx file.
        records_file_path (str): Path for the output records .xlsx file (single file, multiple sheets).
        records_html_folder (str): Path for the output folder for HTML files.
        sheet_name (str): Name of the sheet to read data from in the input file. Defaults to 'Sheet1'.
    """
    # Read the input Excel file from the specified sheet
    df_input = pd.read_excel(input_file_path, sheet_name=sheet_name)

    # --- Convert column names to strings ---
    df_input.columns = df_input.columns.astype(str)

    tc_column_mapping = {}
    for col in df_input.columns:
        if col.startswith('TC') and col[2:].isdigit():
            tc_column_mapping[col] = col[2:] # Remove the 'TC' prefix

    # Rename the columns in the DataFrame
    df_input.rename(columns=tc_column_mapping, inplace=True)

    # --- Define the column names for the 18 aspects (TC1 to TC18) ---
    aspect_columns = [str(i) for i in range(1, 19)]

    # --- Define the NEW grouping ---
    group1_columns = [str(i) for i in range(1, 6)]  # Aspects 1-5 -> Group 1
    group2_columns = [str(i) for i in range(6, 13)] # Aspects 6-12 -> Group 2
    group3_columns = [str(i) for i in range(13, 17)] # Aspects 13-16 -> Group 3
    group4_columns = [str(i) for i in range(17, 19)] # Aspects 17-18 -> Group 4

    # --- Prepare the output data structure for the summary ---
    groupby_cols = ['Năm học', 'Học kỳ', 'Mã LHP', 'Tên học phần', 'Giảng viên', 'Khoa']
    
    agg_dict = {col: 'mean' for col in aspect_columns}
    for col in groupby_cols:
        agg_dict[col] = 'first'

    df_grouped = df_input.groupby(groupby_cols).agg(agg_dict).reset_index(drop=True)
    df_counts = df_input.groupby(groupby_cols).size().reset_index(name='Số phiếu')
    df_output_summary = pd.concat([df_counts, df_grouped[aspect_columns]], axis=1)

    # Rename the 18 aspect columns to TC1-TC18
    aspect_rename_map = {old: f'TC{i}' for i, old in enumerate([str(j) for j in range(1, 19)], 1)}
    df_output_summary.rename(columns=aspect_rename_map, inplace=True)

    # Calculate NEW group averages and overall average
    tc_group1_cols = [f'TC{i}' for i in range(1, 6)]
    tc_group2_cols = [f'TC{i}' for i in range(6, 13)]
    tc_group3_cols = [f'TC{i}' for i in range(13, 17)]
    tc_group4_cols = [f'TC{i}' for i in range(17, 19)]
    all_tc_cols = [f'TC{i}' for i in range(1, 19)]

    # Assign the new names for group averages based on NEW groups
    df_output_summary['TB VĐ 1'] = df_output_summary[tc_group1_cols].mean(axis=1).round(1) # Renamed
    df_output_summary['TB VĐ 2'] = df_output_summary[tc_group2_cols].mean(axis=1).round(1) # Renamed
    df_output_summary['TB VĐ 3'] = df_output_summary[tc_group3_cols].mean(axis=1).round(1) # Renamed
    df_output_summary['TB VĐ 4'] = df_output_summary[tc_group4_cols].mean(axis=1).round(1) # NEW Group Average
    df_output_summary['TB_Chung'] = df_output_summary[all_tc_cols].mean(axis=1).round(1)

    # Round individual TC scores
    for i in range(1, 19):
        tc_col = f'TC{i}'
        df_output_summary[tc_col] = df_output_summary[tc_col].round(1)

    # Reorder columns for the summary file, using the new names for group averages based on NEW groups
    final_col_order = ['Năm học', 'Học kỳ', 'Mã LHP', 'Tên học phần', 'Giảng viên', 'Khoa', 'Số phiếu']
    for i in range(1, 19):
        final_col_order.append(f'TC{i}')
        if i == 5: # After TC5, add TB VĐ 1
            final_col_order.append('TB VĐ 1') # Renamed
        elif i == 12: # After TC12, add TB VĐ 2
            final_col_order.append('TB VĐ 2') # Renamed
        elif i == 16: # After TC16, add TB VĐ 3
            final_col_order.append('TB VĐ 3') # Renamed
        elif i == 18: # After TC18, add TB VĐ 4
            final_col_order.append('TB VĐ 4') # NEW Group Average
    final_col_order.append('TB_Chung')
    df_output_summary = df_output_summary[final_col_order]

    # --- Write the summary file with multiple sheets and weighted averages ---
    with pd.ExcelWriter(output_file_path, engine='openpyxl') as writer:
        # --- Write the main summary sheet (all data) ---
        df_output_summary.to_excel(writer, sheet_name='TongHop', index=False)
        
        # Calculate weighted averages for the main sheet (all data) - TC1 to TC18 only
        total_rates_main = df_output_summary['Số phiếu'].sum()
        weighted_averages_main = {}
        for col in tc_group1_cols + tc_group2_cols + tc_group3_cols + tc_group4_cols: # Iterate only over TC1-TC18
            weighted_sum = (df_output_summary[col] * df_output_summary['Số phiếu']).sum()
            weighted_averages_main[col] = round(weighted_sum / total_rates_main, 1) if total_rates_main != 0 else 0.0

        # Calculate the average of the weighted averages (TC1-TC18) for the main sheet
        avg_of_weighted_averages_main = round(sum(weighted_averages_main.values()) / len(weighted_averages_main), 1) if weighted_averages_main else 0.0

        # Access the main sheet to add weighted averages
        workbook = writer.book
        main_sheet = workbook['TongHop']
        
        # Determine the row number for the weighted averages (after data rows)
        start_row = len(df_output_summary) + 2 # +1 for header, +1 to get the next empty row
        
        # Add the label "Trung bình có trọng số (TC1-TC18)" to the first column of the new row
        main_sheet.cell(row=start_row, column=1, value="Trung bình có trọng số (TC1-TC18)")
        
        # Find and fill the cells corresponding to the TC1-TC18 columns with weighted averages
        for col_idx, col_name in enumerate(df_output_summary.columns):
            if col_name in weighted_averages_main:
                main_sheet.cell(row=start_row, column=col_idx + 1, value=weighted_averages_main[col_name])

        # Determine the row number for the average of weighted averages (after the weighted averages row)
        start_row_avg = start_row + 1
        
        # Add the label "Trung bình chung (TC1-TC18)" to the first column of the new row
        main_sheet.cell(row=start_row_avg, column=1, value="Trung bình chung (TC1-TC18)")
        
        # Fill the cell corresponding to the overall average column (TB_Chung) with the calculated average
        tb_chung_idx = df_output_summary.columns.get_loc('TB_Chung')
        main_sheet.cell(row=start_row_avg, column=tb_chung_idx + 1, value=avg_of_weighted_averages_main)


        # --- Write separate sheets for each faculty and calculate their weighted averages ---
        faculties = df_output_summary['Khoa'].unique()
        for faculty in faculties:
            # Filter data for the current faculty
            df_faculty = df_output_summary[df_output_summary['Khoa'] == faculty].copy()
            
            # Sanitize faculty name for sheet name
            sanitized_faculty_name = "".join(c for c in faculty if c not in r'\/:*?"<>|[]')
            sanitized_faculty_name = sanitized_faculty_name.replace(' ', '_') # Replace spaces
            sanitized_faculty_name = sanitized_faculty_name[:31] # Limit length
            
            # Write the faculty data to a new sheet
            df_faculty.to_excel(writer, sheet_name=sanitized_faculty_name, index=False)
            
            # Calculate weighted averages for this faculty - TC1 to TC18 only
            total_rates_faculty = df_faculty['Số phiếu'].sum()
            weighted_averages_faculty = {}
            for col in tc_group1_cols + tc_group2_cols + tc_group3_cols + tc_group4_cols: # Iterate only over TC1-TC18
                weighted_sum = (df_faculty[col] * df_faculty['Số phiếu']).sum()
                weighted_averages_faculty[col] = round(weighted_sum / total_rates_faculty, 1) if total_rates_faculty != 0 else 0.0

            # Calculate the average of the weighted averages (TC1-TC18) for the faculty sheet
            avg_of_weighted_averages_faculty = round(sum(weighted_averages_faculty.values()) / len(weighted_averages_faculty), 1) if weighted_averages_faculty else 0.0

            # Access the faculty sheet to add weighted averages
            faculty_sheet = workbook[sanitized_faculty_name]
            
            # Determine the row number for the weighted averages (after data rows)
            start_row_faculty = len(df_faculty) + 2 # +1 for header, +1 to get the next empty row
            
            # Add the label "Trung bình có trọng số (TC1-TC18)" to the first column of the new row
            faculty_sheet.cell(row=start_row_faculty, column=1, value="Trung bình có trọng số (TC1-TC18)")
            
            # Find and fill the cells corresponding to the TC1-TC18 columns with weighted averages
            for col_idx, col_name in enumerate(df_faculty.columns):
                if col_name in weighted_averages_faculty:
                    faculty_sheet.cell(row=start_row_faculty, column=col_idx + 1, value=weighted_averages_faculty[col_name])

            # Determine the row number for the average of weighted averages (after the weighted averages row)
            start_row_avg_faculty = start_row_faculty + 1
            
            # Add the label "Trung bình chung (TC1-TC18)" to the first column of the new row
            faculty_sheet.cell(row=start_row_avg_faculty, column=1, value="Trung bình chung (TC1-TC18)")
            
            # Fill the cell corresponding to the overall average column (TB_Chung) with the calculated average
            tb_chung_idx_faculty = df_faculty.columns.get_loc('TB_Chung')
            faculty_sheet.cell(row=start_row_avg_faculty, column=tb_chung_idx_faculty + 1, value=avg_of_weighted_averages_faculty)


    print(f"Summary file saved successfully to: {output_file_path}")

    # --- Prepare the output data structure for the records (from the summary) ---
    # Group the *summary* data by lecturer
    lecturer_groups_summary = df_output_summary.groupby('Giảng viên')

    # --- Write the records file with multiple sheets and adjusted column widths ---
    with pd.ExcelWriter(records_file_path, engine='openpyxl') as writer:
        for lecturer_name, group_data in lecturer_groups_summary:
            # Sanitize the lecturer name to be a valid Excel sheet name
            sanitized_name = "".join(c for c in lecturer_name if c not in r'\/:*?"<>|[]')
            sanitized_name = sanitized_name.replace(' ', '_') # Replace spaces
            sanitized_name = sanitized_name[:31] # Limit length
            
            # Write the lecturer's summary data to a new sheet
            group_data.to_excel(writer, sheet_name=sanitized_name, index=False)
            
            # Access the openpyxl workbook and worksheet to adjust column widths
            workbook = writer.book
            if(sanitized_name not in workbook.worksheets): continue
            worksheet = workbook[sanitized_name] # Now the sheet name should be valid
            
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
    lecturers = df_output_summary['Giảng viên'].unique()
    for lecturer_name in lecturers:
        # Sanitize the lecturer name for filenames
        sanitized_name = "".join(c if c not in r'\/:*?"<>|' else '_' for c in lecturer_name)
        sanitized_name = sanitized_name.strip().replace(' ', '_')
        filename_base = sanitized_name[:240]

        # --- Save individual HTML file (with new groups, even border styling and merged headers, excluding So Phieu) ---
        create_html_report(df_output_summary, lecturer_name, records_html_folder)

        # --- Save individual Comparison HTML chart file ---
        create_comparison_html(df_output_summary, lecturer_name, records_html_folder, school_avg=4.4)

    print(f"Records HTML folder '{records_html_folder}' created and populated successfully.")


# --- Example usage ---
input_file = 'data4.xlsx' # Path to your input file
output_file = 'lecturer_ratings_summary.xlsx' # Path for the output summary file
records_file = 'records.xlsx' # Path for the output records file (single file, multiple sheets)
records_html_dir = 'records_html' # Name of the folder for records HTML files

# Call the function with the default sheet name
process_lecturer_ratings_and_records(input_file, output_file, records_file, records_html_dir)

# Or, if the data is in a different sheet, for example 'Data':
# process_lecturer_ratings_and_records(input_file, output_file, records_file, records_html_dir, sheet_name='Data')