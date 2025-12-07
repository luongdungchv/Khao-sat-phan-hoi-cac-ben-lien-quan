import pandas as pd
import os
from openpyxl.utils import get_column_letter # Import to get column letters

def process_lecturer_ratings_and_records(input_file_path, output_file_path, records_file_path):
    """
    Reads an Excel file containing student ratings and outputs:
    1. An aggregated summary for each lecturer per teaching unit (XLSX).
    2. A single Excel file 'records.xlsx' with sheets for each lecturer's summary records,
       with column widths adjusted to fit the content.
    """
    # Read the input Excel file
    df_input = pd.read_excel(input_file_path, sheet_name='Xuly_TH')

    # --- Convert column names to strings ---
    df_input.columns = df_input.columns.astype(str)

    # --- Define the column names for the 18 aspects (TC1 to TC18) ---
    aspect_columns = [str(i) for i in range(1, 19)]

    # --- Define the grouping ---
    group1_columns = [str(i) for i in range(1, 6)]  # Aspects 1-5 -> Group 1
    group2_columns = [str(i) for i in range(6, 14)] # Aspects 6-13 -> Group 2
    group3_columns = [str(i) for i in range(14, 19)] # Aspects 14-18 -> Group 3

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

    # Calculate group averages and overall average
    tc_group1_cols = [f'TC{i}' for i in range(1, 6)]
    tc_group2_cols = [f'TC{i}' for i in range(6, 14)]
    tc_group3_cols = [f'TC{i}' for i in range(14, 19)]
    all_tc_cols = [f'TC{i}' for i in range(1, 19)]

    df_output_summary['TB_Nhóm_1'] = df_output_summary[tc_group1_cols].mean(axis=1).round(1)
    df_output_summary['TB_Nhóm_2'] = df_output_summary[tc_group2_cols].mean(axis=1).round(1)
    df_output_summary['TB_Nhóm_3'] = df_output_summary[tc_group3_cols].mean(axis=1).round(1)
    df_output_summary['TB_Chung'] = df_output_summary[all_tc_cols].mean(axis=1).round(1)

    # Round individual TC scores
    for i in range(1, 19):
        tc_col = f'TC{i}'
        df_output_summary[tc_col] = df_output_summary[tc_col].round(1)

    # Reorder columns for the summary file
    final_col_order = ['Năm học', 'Học kỳ', 'Mã LHP', 'Tên học phần', 'Giảng viên', 'Khoa', 'Số phiếu']
    for i in range(1, 19):
        final_col_order.append(f'TC{i}')
        if i == 5:
            final_col_order.append('TB_Nhóm_1')
        elif i == 13:
            final_col_order.append('TB_Nhóm_2')
        elif i == 18:
            final_col_order.append('TB_Nhóm_3')
    final_col_order.append('TB_Chung')
    df_output_summary = df_output_summary[final_col_order]

    # --- Write the summary file ---
    df_output_summary.to_excel(output_file_path, index=False, engine='openpyxl')
    print(f"Summary file saved successfully to: {output_file_path}")

    # --- Prepare the output data structure for the records (from the summary) ---
    # Group the *summary* data by lecturer
    lecturer_groups_summary = df_output_summary.groupby('Giảng viên')

    # --- Write the records file with multiple sheets and adjusted column widths ---
    with pd.ExcelWriter(records_file_path, engine='openpyxl') as writer:
        for lecturer_name, group_data in lecturer_groups_summary:
            # Sanitize the lecturer name to be a valid Excel sheet name
            sanitized_name = "".join(c for c in lecturer_name if c not in r'\/:*?"<>|[]')
            sanitized_name = sanitized_name[:31] # Limit length
            
            # Write the lecturer's summary data to a new sheet
            group_data.to_excel(writer, sheet_name=sanitized_name, index=False)
            
            # Access the openpyxl workbook and worksheet to adjust column widths
            workbook = writer.book
            print((sanitized_name, sanitized_name in workbook.sheetnames))
            if (sanitized_name not in workbook.sheetnames):
                continue
            worksheet = workbook[sanitized_name]
            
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
                
    print(f"Records file saved successfully to: {records_file_path}")


# --- Example usage ---
input_file = 'data.xlsx' # Path to your input file
output_file = 'lecturer_ratings_summary.xlsx' # Path for the output summary file
records_file = 'records.xlsx' # Path for the output records file (single file, multiple sheets)

process_lecturer_ratings_and_records(input_file, output_file, records_file)