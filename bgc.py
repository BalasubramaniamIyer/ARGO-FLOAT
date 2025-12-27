from erddapy import ERDDAP
from datetime import datetime, timedelta

print("Initializing ERDDAP client...")
# Initialize the ERDDAP client for the Ifremer server
e = ERDDAP(
    server="https://www.ifremer.fr/erddap/",
    protocol="tabledap",
)

# Set the dataset ID for synthetic BGC-Argo floats
e.dataset_id = "ArgoFloats-synthetic-BGC"

# Define the variables you want to retrieve
e.variables = [
    "platform_number",
]

# Define the constraints for your query
one_year_ago = (datetime.utcnow() - timedelta(days=365)).strftime('%Y-%m-%dT%H:%M:%SZ')
e.constraints = {
    "time>=": one_year_ago,
    "longitude>=": 30,
    "longitude<=": 110,
    "latitude>=": -40,
    "latitude<=": 30,
}

print("Fetching data from ERDDAP server...")
try:
    # to_pandas() executes the query and returns a pandas DataFrame
    df = e.to_pandas()

    # The platform_number column might have a different name in the response,
    # e.g., 'platform_number (unitless)'. We find it dynamically.
    platform_col = [col for col in df.columns if 'platform_number' in col][0]
    
    unique_ids = df[platform_col].unique().tolist()

    if unique_ids:
        print(f"\nSuccessfully found {len(unique_ids)} active BGC floats in the Indian Ocean.")
        print("Here are some of the IDs:")
        print(unique_ids[:20])
    else:
        print("\nNo active floats were found matching the criteria.")

except Exception as error:
    print(f"\nAn error occurred: {error}")

