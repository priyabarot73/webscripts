import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0
unit_id = 559
faculty_classification_list = "-1,-54,-52,-2,0,5,6,9,-51,-53,-57"
term_start = "2021/05"

# Set debug and test mode based on arguments
args = parse_arguments()
destination = args.destination
debug = args.debug == 'yes'
test_mode = args.test == 'yes'

if debug:
    print(f"Debug mode: {'enabled' if debug else 'disabled'}")
    print(f"Destination: {destination}")
    print(f"Test mode: {'enabled' if test_mode else 'disabled'}")

# Create a DatabaseUtils instance and establish database connection
db_utils = DatabaseUtils(destination, debug)
db_utils.get_database_connection()

# API request to fetch classification details
url = f"https://faculty180.interfolio.com/api.php/facultyclassificationdata?data=detailed&unitid={unit_id}&facultyclassificationlist={faculty_classification_list}&termstart={term_start}&token={token}"
headers = {'Content-Type': 'application/json'}
response = requests.get(url, headers=headers)
classification_information = response.json()

if len(classification_information) != 0:
    # Execute stored procedure to delete classification data for the given term
    db_utils.execute_stored_proc("[Panther180].[SP_D_CLASSIFICATION]", [term_start], test_mode)

    # Iterate through the classification information and insert into the database
    for key, info in classification_information.items():
        panther_id = key
        
        # Extract information with default fallback values
        faculty_sufficiency = info.get('AACSB: Faculty Sufficiency', "")
        faculty_qualification = info.get('AACSB: Faculty Qualification Group', "")
        faculty_rank = info.get('Faculty Rank', "")
        tenure_status = info.get('Tenure Status', "")
        employment_status = info.get('Employment Status', "")
        grbu = info.get('GRBU', "")
        acadplan_subplan = info.get('Academic Plan: sub plan', "")
        discipline = info.get('AACSB Discipline', "")
        prof_responsibilities = info.get('AACSB: Professional Responsibilities', "")
        mission_percent = info.get('AACSB: Percent Time Devoted to Mission', "")

        # Parameters for inserting classification information
        params = [
            panther_id, term_start, faculty_qualification, faculty_sufficiency, faculty_rank,
            tenure_status, employment_status, grbu, acadplan_subplan, discipline,
            prof_responsibilities, mission_percent
        ]

        # Execute stored procedure to insert classification data
        db_utils.execute_stored_proc("[Panther180].[SP_I_CLASSIFICATION]", params, test_mode)

# Final output
print(f"Total Count: {len(classification_information)}")

# Close the database connection
db_utils.close_database_connection()
