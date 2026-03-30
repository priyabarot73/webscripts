import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0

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

# Prepare for deleting faculty table before insertion
db_utils.execute_stored_proc("[Panther180].[SP_D_FACULTY]", [], test_mode)

# Iterate over faculty list
for faculty in faculty_list:
    panther_id = faculty.PERS_CAMPUS_ID
    total_faculty_count += 1
    
    # API request to fetch citation details
    url = f"https://faculty180.interfolio.com/api.php/users/{panther_id}?data=detailed&token={token}"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    if len(citation_information) != 0:
        for user_info in citation_information:
            # Extract details from the response
            pantherid = user_info.get('userid', "")
            firstname = user_info.get('firstname', "")
            middlename = user_info.get('middlename', "")
            lastname = user_info.get('lastname', "")
            employmentstatus = user_info.get('employmentstatus', "")
            orcid = user_info.get('orcid', "")
            email = user_info.get('email', "")
            photo = user_info.get('photo', "")
            photo_thumb = user_info.get('photo_thumb', "")
            position = user_info.get('position', "")
            rank = user_info.get('rank', "")
            facultyurl = user_info.get('url', "")
            lastlogin = user_info.get('lastlogin', "")

            # Execute stored procedure to insert faculty information
            params = [
                pantherid, firstname, middlename, lastname, employmentstatus,
                orcid, email, photo, photo_thumb, position, rank, facultyurl, lastlogin
            ]
            
            db_utils.execute_stored_proc("[Panther180].[SP_I_FACULTY]", params, test_mode)

# Final output
print(f"Total Faculty: {total_faculty_count}")

# Close the database connection
db_utils.close_database_connection()
