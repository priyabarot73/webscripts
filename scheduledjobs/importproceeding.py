import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"
total_faculty_count = 0
total_proceeding_count = 0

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

# Iterate over faculty list and process their proceedings
for faculty in faculty_list:
    panther_id = faculty.PERS_CAMPUS_ID
    total_faculty_count += 1
   
    # API Request to fetch citation details for the faculty member
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-21?data=detailed&userlist={panther_id}&type=Proceeding&token={token}&activityclassificationpull=-5,48,349,-19,-16,81"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    # Delete all proceedings for the current faculty member
    if citation_information.get('total_count', 0) != 0:
        # Clear the existing proceedings data for the current faculty
        db_utils.execute_stored_proc("[Panther180].[SP_D_PROCEEDINGS]", [panther_id], test_mode)
        
    for i in range(citation_information['total_count']):
        activity = citation_information['results']['-21'][i]
        activity_id = activity.get('activityid', '')
        date_created = activity.get('date_created', '')
        last_updated = activity.get('last_updated', '')

        fields = activity.get('fields', {})
        title = fields.get('Paper Title', '').replace("<p>", "").replace("</p>", "")
        year = fields.get('Year', '')
        date = fields.get('Date', '')
        publisher = fields.get('Publisher', '')
        conference = fields.get('Conference Name', '')
        location = fields.get('Location', '')
        proceeding_url = fields.get('URL', '')
        peer_review = fields.get('Peer Reviewed / Juried?', '')
        aacsb_professional_practice = fields.get('AACSB: Professional Practice Standards or Public Policy', '')
        aacsb_scholarly_type = fields.get('AACSB: Scholarly Type', '')
        community_engagement = fields.get('Activity Considered Community Engagement/Community-Engaged Scholarship?', '')

        status_info = activity.get('status', [{}])[0]
        status_term = status_info.get('term', '')
        status_year = status_info.get('year', '')
        status_term_id = status_info.get('termid', '')
        status = status_info.get('status', '')

        # Insert formatted proceeding data into the database
        params = [
            panther_id, activity_id, date_created, last_updated, title, year, date, publisher,
            conference, location, proceeding_url, peer_review, aacsb_professional_practice,
            aacsb_scholarly_type, community_engagement, status, status_term, status_year, status_term_id
        ]
        db_utils.execute_stored_proc("[Panther180].[SP_I_PROCEEDING]", params, test_mode)

    # Update total scholarly activity  count
    total_proceeding_count += citation_information.get('total_count', 0)
        
    # Print progress (for debugging purposes)
    if debug:
        print(f"{panther_id}: {citation_information.get('total_count', 0)}")

# Output total counts for faculty and proceedings processed
print(f"Total Faculty: {total_faculty_count}")
print(f"Total Proceedings: {total_proceeding_count}")

# Close database connection
db_utils.close_database_connection()
