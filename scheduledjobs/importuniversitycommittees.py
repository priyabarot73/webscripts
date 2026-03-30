import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0
total_university_committees_count = 0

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
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-5?data=detailed&userlist={panther_id}&token={token}&activityclassificationpull=159,259,288,318,6,99"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    # Clear existing committees data for the current faculty member
    if citation_information.get('total_count', 0) != 0:
        # Execute stored procedure to delete existing committees
        db_utils.execute_stored_proc("[Panther180].[SP_D_UNIVERSITY_COMMITTEES]", [panther_id], test_mode)

    # Process each committees from the API response
    for i in range(citation_information['total_count']):
        activity = citation_information['results']['-5'][i]
        activity_id = activity.get('activityid', '')
        date_created = activity.get('date_created', '')
        last_updated = activity.get('last_updated', '')

        # Extract fields with conditional checks for missing keys
        fields = activity.get('fields', {})
        start_term = fields.get('Start Term', '')
        end_term = fields.get('End Term', '')
        committee_name = fields.get('Committee Name', '')
        uncontrolled_name = fields.get('Uncontrolled Name', '')
        short_description = fields.get('Short Description', '')
        responsibility = fields.get('Responsibility', '')
        unitid = fields.get('UnitID', '')
        committeeid = fields.get('Committee ID', '')
        activity_component = fields.get('Does this activity have an International or Intercultural Component?', '')
        level_service = fields.get('Level of Service', '')

        # Insert the committees into the database
        params = [
            panther_id, activity_id, date_created, last_updated, start_term, end_term, committee_name,
            uncontrolled_name, short_description, responsibility, unitid, committeeid, activity_component, level_service
        ]
        db_utils.execute_stored_proc("[Panther180].[SP_I_UNIVERSITY_COMMITTEES]", params, test_mode)

    # Update total committees count
    total_university_committees_count += citation_information.get('total_count', 0)

    # Print progress (for debugging purposes)
    if debug:
        print(f"{panther_id}: {citation_information.get('total_count', 0)}")

# Final output
print(f"Total Faculty: {total_faculty_count}")
print(f"Total University Committees: {total_university_committees_count}")

# Close the database connection
db_utils.close_database_connection()
