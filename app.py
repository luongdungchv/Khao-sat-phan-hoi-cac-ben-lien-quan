import pandas as pd
import os

def process_lecturer_ratings_and_records(input_file_path, output_file_path, records_folder_path):
    """
    Reads an Excel file containing student ratings and outputs:
    1. An aggregated summary for each lecturer per teaching unit.
    2. A folder 'records' containing a separate XLSX file for each lecturer's summary records.

    Args:
        input_file_path (str): Path to the input .xlsx file.
        output_file_path (str): Path to the output summary .xlsx file.
        records_folder_path (str): Path to the output folder for records.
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

    # --- Create the records folder if it doesn't exist ---
    os.makedirs(records_folder_path, exist_ok=True)

    # --- Write the summary records for each lecturer into the folder as XLSX ---
    for lecturer_name, group_data in lecturer_groups_summary:
        # Sanitize the lecturer name to be a valid filename
        sanitized_name = "".join(c if c not in r'\/:*?"<>|' else '_' for c in lecturer_name)
        sanitized_name = sanitized_name.strip().replace(' ', '_')
        filename_base = sanitized_name[:240] 
        filename = f"{filename_base}.xlsx" # Change extension to .xlsx
        full_path = os.path.join(records_folder_path, filename)
        
        # Write the lecturer's summary data to the XLSX file
        group_data.to_excel(full_path, index=False, engine='openpyxl') # Use openpyxl for writing xlsx
    
    print(f"Records folder '{records_folder_path}' created and populated with summary XLSX files successfully.")


# --- Example usage ---
input_file = 'data.xlsx' # Path to your input file
output_file = 'lecturer_ratings_summary.xlsx' # Path for the output summary file
records_folder = 'records' # Name of the folder for records

process_lecturer_ratings_and_records(input_file, output_file, records_folder)