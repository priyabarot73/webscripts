import requests
import json
from common_utils import DatabaseUtils, parse_arguments

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0
total_all_scholarly_activities_count = 0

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
faculty_query = "[ACADEMICS].[SP_R_INSTRUCTOR] '%', '2021-2022', '1218,1221,1225', 'FAC,ADJ,GA', 1, 'CBADM', '%', 'CBA'"
db_utils.cursor.execute(faculty_query)
faculty_list = db_utils.cursor.fetchall()

# Iterate over faculty list
for faculty in faculty_list:
    panther_id = faculty.PERS_CAMPUS_ID
    total_faculty_count += 1

    # API request to fetch citation details
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-21?data=detailed&userlist={panther_id}&token={token}&activityclassificationpull=48,-19,-16,-18,81"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    # Clear existing scholarly activity data for the current faculty member
    if citation_information.get('total_count', 0) != 0:
        # Execute stored procedure to delete existing scholarly activity 
        db_utils.execute_stored_proc("[Panther180].[SP_D_ALL_SCHOLARLY_ACTIVITIES]",[panther_id],test_mode)
    
    # Process each scholarly activity from the API response
    for i in range(citation_information['total_count']):
        activity = citation_information['results']['-21'][i]
        activityID = activity.get('activityid', '')
        date_created = activity.get('date_created', '')
        last_updated = activity.get('last_updated', '')

        # Extract specific fields with default values if not found
        fields = activity.get('fields', {})
        type_ = fields.get('Type', '')
        peer_review = fields.get('Peer Reviewed / Juried?', '')
        aacsb_professional_practice = fields.get('AACSB: Professional Practice Standards or Public Policy', '')
        aacsb_scholarly_type = fields.get('AACSB: Scholarly Type', '')
        aacsb_research_award = fields.get('AACSB: Competitive Research Award', '')
        community_engagement = fields.get('Activity Considered Community Engagement/Community-Engaged Scholarship?', '')

        # Extract status fields
        status_info = activity.get('status', [{}])[0]
        status = status_info.get('status', '')
        status_term = status_info.get('term', '')
        status_year = status_info.get('year', '')
        status_term_id = status_info.get('termid', '')
        
        # Insert the scholarly activity into the database
        params = [
                panther_id, activityID, date_created, last_updated, type_,
                peer_review, aacsb_professional_practice, aacsb_scholarly_type,
                aacsb_research_award, community_engagement, status, status_term,
                status_year, status_term_id
        ]       
        db_utils.execute_stored_proc("[Panther180].[SP_I_ALL_SCHOLARLY_ACTIVITIES]", params, test_mode)
    
    # Update total scholarly activity  count
    total_all_scholarly_activities_count += citation_information.get('total_count', 0)
        
    # Print progress (for debugging purposes)
    if debug:
        print(f"{panther_id}: {citation_information.get('total_count', 0)}")

# Final Output
print(f"Total Faculty: {total_faculty_count}")
print(f"Total All Scholarly Activities: {total_all_scholarly_activities_count}")

# Close the database connection
db_utils.close_database_connection()
