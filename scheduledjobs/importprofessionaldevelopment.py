import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0
total_professional_development_count = 0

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
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-19?data=detailed&userlist={panther_id}&token={token}&activityclassificationpull=159,259,1,318,288,633"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    # Clear existing Professional Development data for the current faculty member
    if citation_information.get('total_count', 0) != 0:
        # Execute stored procedure to delete existing Professional Development
        db_utils.execute_stored_proc("[Panther180].[SP_D_PROFESSIONAL_DEVELOPMENT]", [panther_id], test_mode)

    # Process each Professional Development from the API response
    for i in range(citation_information['total_count']):
        activity = citation_information['results']['-19'][i]
        activity_id = activity.get('activityid', '')
        date_created = activity.get('date_created', '')
        last_updated = activity.get('last_updated', '')

        # Extract fields with conditional checks for missing keys
        fields = activity.get('fields', {})
        start_term = fields.get('Start Term', '')
        end_term = fields.get('End Term', '')
        title = fields.get('Title', '')
        cpe_hours = fields.get('CPE Hours', '')
        city = fields.get('City', '')
        state = fields.get('State or Province', '')
        description = fields.get('Description', '')
        international = fields.get('Does this activity have an International or Intercultural Component?', '')
        country = fields.get('If yes, Principal country or region/city', '')
        category = fields.get('Category', '')
        short_description = fields.get('Short description', '')
        theme = fields.get('Theme (e.g. global water/sustainability)?', '')
        scope = fields.get('Scope', '')

        # Insert the Professional Development into the database
        params = [
            panther_id, activity_id, date_created, last_updated, 
            start_term, end_term, title, cpe_hours, city, state, description,
            international, country, category, short_description, theme, scope
        ]
        db_utils.execute_stored_proc("[Panther180].[SP_I_PROFESSIONAL_DEVELOPMENT]", params, test_mode)

    # Update total Professional Development count
    total_professional_development_count += citation_information.get('total_count', 0)

    # Print progress (for debugging purposes)
    if debug:
        print(f"{panther_id}: {citation_information.get('total_count', 0)}")

# Final output
print(f"Total Faculty: {total_faculty_count}")
print(f"Total Professional Development Updated: {total_professional_development_count}")

# Close the database connection
db_utils.close_database_connection()
