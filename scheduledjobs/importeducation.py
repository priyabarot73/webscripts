import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0
total_education_count = 0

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

# Execute the stored procedure to get faculty list
faculty_query = "[ACADEMICS].[SP_S_INSTRUCTOR_AND_PHD] 'CBADM'"
db_utils.cursor.execute(faculty_query)
faculty_list = db_utils.cursor.fetchall()

# Iterate over faculty list
for faculty in faculty_list:
    panther_id = faculty.PERS_CAMPUS_ID
    total_faculty_count += 1
    
    # API request to fetch citation details
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-10?data=detailed&userlist={panther_id}&token={token}"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    # Clear existing education data for the current faculty member
    if citation_information.get('total_count', 0) != 0:
        # Execute stored procedure to delete existing education
        db_utils.execute_stored_proc("[Panther180].[SP_D_EDUCATION]", [panther_id], test_mode)

    # Process each education from the API response
    for i in range(citation_information['total_count']):
        activity = citation_information['results']['-10'][i]
        activity_id = activity.get('activityid', '')
        date_created = activity.get('date_created', '')
        last_updated = activity.get('last_updated', '')

        # Extract fields with conditional checks for missing keys
        fields = activity.get('fields', {})
        level_of_degree = fields.get('Level of Degree', '')
        degree = fields.get('Degree', '')
        year_conferred = fields.get('Year Conferred', '')
        discipline = fields.get('Discipline', '')
        granting_institution = fields.get('Granting Institution', '')
        city = fields.get('City', '')
        state = fields.get('State or Province', '')
        nation = fields.get('Nation', '')
        highest_degree = fields.get('Highest Degree Earned', '')
        terminal_degree = fields.get('Terminal Degree', '')

        # Insert the education into the database
        params = [
            panther_id, activity_id, date_created, last_updated, level_of_degree, degree, year_conferred,
            discipline, granting_institution, city, state, nation, highest_degree, terminal_degree
        ]
        db_utils.execute_stored_proc("[Panther180].[SP_I_EDUCATION]", params, test_mode)

    # Update total education count
    total_education_count += citation_information.get('total_count', 0)

    # Print progress (for debugging purposes)
    if debug:
        print(f"{panther_id}: {citation_information.get('total_count', 0)}")

# Final output
print(f"Total Faculty: {total_faculty_count}")
print(f"Total Education Updated: {total_education_count}")

# Close the database connection
db_utils.close_database_connection()
