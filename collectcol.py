import os
import xarray as xr

# Directory where the float files are stored (update this if your path is different)
FLOAT_ID = '1902457'
BASE_DIR = 'argo_downloads'  # This is the output directory from previous scripts
FLOAT_DIR = os.path.join(BASE_DIR, FLOAT_ID)

# List of expected file types for the float, now including Sprof.nc file
FILE_TYPES = [
    f"{FLOAT_ID}_prof.nc",
    f"{FLOAT_ID}_meta.nc",
    f"{FLOAT_ID}_tech.nc",
    f"{FLOAT_ID}_Sprof.nc"  # Added to extract Sprof data variables
]

def extract_variables_from_file(file_path):
    """
    Extracts and prints the variables from a single netCDF file using xarray.
    Returns a dictionary of variable names and their data for further use.
    """
    try:
        # Load the netCDF file
        ds = xr.open_dataset(file_path)
        print(f"\nSuccessfully loaded: {os.path.basename(file_path)}")
        
        # Extract variables as a dictionary {variable_name: data_array}
        variables_dict = {var: ds[var] for var in ds.variables}
        
        # Print the list of variables
        print("Available variables:")
        for var in variables_dict:
            print(f"  - {var} (shape: {variables_dict[var].shape}, dtype: {variables_dict[var].dtype})")
        
        # Example: Print a sample of data from a key variable (e.g., 'TEMP' if available)
        if 'TEMP' in variables_dict:
            print("\nSample data from 'TEMP':")
            print(variables_dict['TEMP'][:5])  # First 5 values
        
        ds.close()  # Close the dataset to free resources
        return variables_dict
    
    except Exception as e:
        print(f"Failed to load {os.path.basename(file_path)}: {e}")
        return {}

def main():
    if not os.path.exists(FLOAT_DIR):
        print(f"Error: Directory '{FLOAT_DIR}' not found. Make sure you've downloaded the files for float {FLOAT_ID}.")
        return
    
    all_data = {}  # To store data from all files
    
    for file_name in FILE_TYPES:
        file_path = os.path.join(FLOAT_DIR, file_name)
        if os.path.exists(file_path):
            print(f"\nProcessing file: {file_name}")
            file_data = extract_variables_from_file(file_path)
            all_data[file_name] = file_data
        else:
            print(f"Warning: File '{file_name}' not found in '{FLOAT_DIR}'.")
    
    # Optional: Save extracted data to a file or further process it
    # For example, you could save to CSV or use in your Django/PostgreSQL project
    
    print("\nExtraction complete. You can now use the 'all_data' dictionary for further analysis.")

if __name__ == "__main__":
    main()
