import requests
import json
from common_utils import DatabaseUtils, parse_arguments
from datetime import datetime, timedelta

def articlemissing(db_utils, activityid)->bool:
    """ 
    Run a query to check if this activity id exists in the book table
    """

    query = "SELECT COUNT(*) FROM panther180.book WHERE activity_id = ?"
    db_utils.cursor.execute(query, activityid)
    result = db_utils.cursor.fetchone()
    
    # Return True if the activity ID is missing, otherwise return False
    return result[0] == 0

def needsupdate(db_utils,pantherID,activityID,datecreated,lastupdated)->bool:
    """
    Check if this activity was created or updated but not imported or 
    is missing from the book table
    """

    global missing_count, last_updated_count
    # Check if the activity is missing from the table   
    if articlemissing(db_utils, activityID):
        missing_count += 1  # Increment the missing activity counter
        if debug:
                print(f"..Article is missing..")
        return True
    
    # Check if the activity is present but needs updating
    query = "SELECT [LAST_UPDATED], [DATE_IMPORTED] FROM Panther180.book WHERE PANTHER_ID = ? AND ACTIVITY_ID = ?"
    db_utils.cursor.execute(query, (pantherID, activityID))
    result = db_utils.cursor.fetchone()

    if result:
        db_LAST_UPDATED, db_DATE_IMPORTED = result
        lastupdated_dt = datetime.strptime(lastupdated, '%Y-%m-%d %H:%M:%S')
        db_lastupdated_dt = datetime.strptime(db_LAST_UPDATED, '%Y-%m-%d %H:%M:%S')
        # Update if the last updated date in the source is more recent than last imported in the database
        if lastupdated_dt > db_lastupdated_dt:
            last_updated_count += 1  # Increment the last updated counter
            if debug:
                print(f"..Panther180 LAST_UPDATED: {db_lastupdated_dt}..")
            return True
    return False

# Token for Faculty180 API access
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counts
total_faculty_count = 0
total_book_count = 0
missing_count = 0
last_updated_count = 0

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
    total_books_updated = 0
    total_faculty_count += 1
    
    # API request to fetch citation details
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-21?data=detailed&userlist={panther_id}&type=Book&token={token}&activityclassificationpull=-5,48,349,-19,-16,81"
    headers = {'Content-Type': 'application/json'}
    response = requests.get(url, headers=headers)
    citation_information = response.json()

    # Check if there are any books
    if citation_information.get('total_count', 0) != 0:

        # Process each book from the API response
        for i in range(citation_information['total_count']):
            activity = citation_information['results']['-21'][i]
            activity_id = activity.get('activityid', '')
            date_created = activity.get('date_created', '')
            last_updated = activity.get('last_updated', '')

            # Check if the activity was created or updated after it's last imported day or missing
            if needsupdate(db_utils, panther_id, activity_id, date_created, last_updated):
                total_book_count += 1
                total_books_updated += 1

                # Extract fields with conditional checks for missing keys
                fields = activity.get('fields', {})
                title = fields.get('Title', '').replace("<p>", "").replace("</p>", "")
                year = fields.get('Year', '')
                edition = fields.get('Edition', '')
                publisher = fields.get('Publisher', '')
                location = fields.get('Location', '')
                pages = fields.get('Pages', '')
                doi = fields.get('DOI', '')
                isbn = fields.get('ISBN', '')
                book_url = fields.get('URL', '')
                book_type = fields.get('Book Type', '')
                peer_review = fields.get('Peer Reviewed / Juried?', '')
                data_source = fields.get('Source of Data', '')
                aacsb_professional_practice = fields.get('AACSB: Professional Practice Standards or Public Policy', '')
                aacsb_scholarly_type = fields.get('AACSB: Scholarly Type', '')
                community_engagement = fields.get('Activity Considered Community Engagement/Community-Engaged Scholarship?', '')

                # Determine the best status
                statusRank = ["comple", "in pre", "accept", "revise", "submit", "in pro", "work d"]
                bestStatus = {"status": "Unknown", "term": "", "year": "", "termid": ""}  # Default value
                if 'status' in activity and activity['status']:
                    beststatus = 0
                    for j, status in enumerate(activity['status']):
                        status_value = status['status'][:6].lower()  # Normalize to lowercase
                        if status_value not in statusRank:
                            continue  # Skip statuses not in the list
                        beststatus_value = activity['status'][beststatus]['status'][:6].lower()
                        if (status['termid'] >= activity['status'][beststatus]['termid'] and
                            statusRank.index(status_value) <= statusRank.index(beststatus_value)):
                            beststatus = j
                    bestStatus = activity['status'][beststatus]
                    status = bestStatus['status']
                    status_term = bestStatus['term']
                    status_year = bestStatus.get('year') 
                    status_term_id = bestStatus.get('termid')
                else:
                    status = bestStatus['status']
                    status_term = bestStatus['term']
                    status_year = bestStatus.get('year') 
                    status_term_id = bestStatus.get('termid')

                # Prepare the book data
                book_struct = {
                    "format": "Book",
                    "sourceTitle": title,
                    "publisherLocation": publisher,
                    "edition": edition,
                    "yearPublished": year,
                    "authors": [],
                }

                if 'coauthors' in activity:                 
                        for author_id, coauthor in activity['coauthors'].items():                       
                            # Append to book_struct if needed
                            book_struct['authors'].append({
                                "function": "author",
                                "firstName": coauthor.get('firstname', ""),
                                "middleName": coauthor.get('middleinitial', ""),
                                "lastName": coauthor.get('lastname', "")
                            })

                # Send data to external API
                citation_url = "https://citationapi.fiu.edu/api/citation"
                citation_response = requests.post(citation_url, json=book_struct, headers={'Content-Type': 'application/json'})
                result = citation_response.text
                                
                # Clear existing Book data for the current faculty member
                params_d = [panther_id, activity_id]
                db_utils.execute_stored_proc("[Panther180].[SP_D_BOOK]", params_d, test_mode)

                # Insert the Book into the database
                params_i = [
                    panther_id, activity_id, date_created, last_updated, title, year, edition, publisher, location,
                    pages, doi, isbn, book_url, book_type, peer_review, data_source, aacsb_professional_practice,
                    aacsb_scholarly_type, community_engagement, status, status_term, status_year, status_term_id, result
                ]
                db_utils.execute_stored_proc("[Panther180].[SP_I_BOOK]", params_i, test_mode)
    if total_books_updated != 0:
        print(f"{panther_id}: {total_books_updated}")

# Final output
print(f"Total Faculty: {total_faculty_count}")
print(f"Total Books Imported: {total_book_count}")
print(f"Book Missing: {missing_count}")
print(f"Book Requiring Update: {last_updated_count}")

# Close the database connection
db_utils.close_database_connection()
