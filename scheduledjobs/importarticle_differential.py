import requests
import json
from common_utils import DatabaseUtils, parse_arguments
from datetime import datetime, timedelta

def articlemissing(db_utils, activityid)->bool:
    """ 
    Checks if a specific activity ID exists in the `journal_article` table.
    
    Parameters:
        db_utils (DatabaseUtils): An instance of the DatabaseUtils class to manage database connections and queries.
        activityid (int): The activity ID of the article.

    Returns:
        bool: True if the activity ID is missing from the table, otherwise False.
    """
    query = "SELECT COUNT(*) FROM panther180.journal_article WHERE activity_id = ?"
    db_utils.cursor.execute(query, activityid)
    result = db_utils.cursor.fetchone()
    
    # Return True if the activity ID is missing, otherwise return False
    return result[0] == 0

def needsupdate(db_utils,pantherID,activityID,datecreated,lastupdated)->bool:
    """
    Checks if an article exists in the `journal_article` table and whether it needs an update.

    Parameters:
        db_utils (DatabaseUtils): An instance of the DatabaseUtils class to manage database connections and queries.
        pantherID (str): The Panther ID of the faculty member.
        activityID (int): The activity ID of the article.
        datecreated (str): The date the article was created.
        lastupdated (str): The date the article was last updated.

    Returns:
        bool: True if the article needs to be updated or if it is missing, otherwise False.
    """

    global article_missing_count, last_updated_count
    # Check if the article is missing from the table   
    if articlemissing(db_utils, activityID):
        article_missing_count += 1  # Increment the missing article counter
        if debug:
                print(f"..Article is missing..")
        return True
    
    # Check if the article is present but needs updating
    query = "SELECT [LAST_UPDATED], [DATE_IMPORTED] FROM Panther180.JOURNAL_ARTICLE WHERE PANTHER_ID = ? AND ACTIVITY_ID = ?"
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

# Faculty180 access Token 
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

# Initialize counters
article_missing_count = 0
last_updated_count = 0

args = parse_arguments()

# Set debug and test mode based on arguments
destination = args.destination
debug = args.debug == 'yes'
test_mode = args.test == 'yes'

if debug:
    print(f"Debug mode: {'enabled' if debug else 'disabled'}")
    print(f"Destination: {destination}")
    print(f"Test mode: {'enabled' if test_mode else 'disabled'}")

# Create a DatabaseUtils instance
db_utils = DatabaseUtils(destination, debug)
db_utils.get_database_connection()

# Get faculty list
query = "EXEC [ACADEMICS].[SP_S_INSTRUCTOR_AND_PHD] 'CBADM'"
db_utils.cursor.execute(query)
facultylist = db_utils.cursor.fetchall()

# Delete current article IDs
if not test_mode:
    db_utils.execute_stored_proc("[Panther180].[SP_D_CURRENT_JOURNAL_ARTICLE_IDS]", test_mode=test_mode)

totalFacultyCount = 0
totalArticleCount = 0

for faculty in facultylist:
    pantherID = faculty.PERS_CAMPUS_ID
    totalArticlesUpdated = 0
    totalFacultyCount += 1
    
    # Get citation details from Faculty180
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-21?data=detailed&userlist={pantherID}&type=Article&token={token}&activityclassificationpull=414,48,349,-19,-16,483,81,2647"
    response = requests.get(url, headers={'Content-Type': 'application/json'}, timeout=60)
    citationinformation = response.json()
    
    if citationinformation['total_count'] != 0:
        for article in citationinformation['results']['-21']:
            activityID = article['activityid']
            datecreated = article['date_created']
            lastupdated = article['last_updated']
            
            # Insert current article IDs
            if not test_mode:
                db_utils.execute_stored_proc("[Panther180].[SP_I_CURRENT_JOURNAL_ARTICLE_IDS]", [
                    pantherID, activityID, datecreated, lastupdated
                ], test_mode=test_mode)
            
            if needsupdate(db_utils, pantherID, activityID, datecreated, lastupdated):
                totalArticleCount += 1
                totalArticlesUpdated += 1
                
                journalStruct = {
                    "format": "Article",
                    "publisherLocation": article['fields'].get('Journal', ""),
                    "sourceTitle": article['fields'].get('Title', "").replace('&lt;p&gt;', '').replace('&lt;/p&gt;', ''),
                    "yearPublished": article['fields'].get('Year', ""),
                    "volume": article['fields'].get('Volume', ""),
                    "issue": article['fields'].get('Issue', ""),
                    "authors": []
                }

                # Determine the best status
                statusRank = ["comple", "in pre", "accept", "revise", "submit", "in pro", "work d"]
                bestStatus = {"status": "Unknown", "term": "", "year": "", "termid": ""}  # Default value
                if 'status' in article and article['status']:
                    beststatus = 0
                    for j, status in enumerate(article['status']):
                        status_value = status['status'][:6].lower()  # Normalize to lowercase
                        if status_value not in statusRank:
                            continue  # Skip statuses not in the list
                        beststatus_value = article['status'][beststatus]['status'][:6].lower()
                        if (status['termid'] >= article['status'][beststatus]['termid'] and
                            statusRank.index(status_value) <= statusRank.index(beststatus_value)):
                            beststatus = j
                    bestStatus = article['status'][beststatus]
                    journalStruct["status"] = bestStatus['status']
                else:
                    journalStruct["status"] = bestStatus['status']

                if 'coauthors' in article:                 
                    for author_id, coauthor in article['coauthors'].items():                       
                        # Append to journalStruct if needed
                        journalStruct['authors'].append({
                            "firstName": coauthor.get('firstname', ""),
                            "middleName": coauthor.get('middleinitial', ""),
                            "lastName": coauthor.get('lastname', "")
                        })

                # Post to citation API
                citation_url = "https://citationapi.fiu.edu/api/citation"
                citation_response = requests.post(citation_url, json=journalStruct, headers={'Content-Type': 'application/json'})
                citationResponse = citation_response.text

                if debug:
                    print(f"datecreated from Faculty180: {datecreated}")
                    print(f"lastupdated from Faculty180: {lastupdated}")
                  
                # Delete existing article
                db_utils.execute_stored_proc("[Panther180].[SP_D_JOURNAL_ARTICLE]", [pantherID, activityID], test_mode=test_mode)

                # Insert formatted article
                db_utils.execute_stored_proc("[Panther180].[SP_I_JOURNAL_ARTICLE]", [
                    pantherID, activityID, datecreated, lastupdated,
                    journalStruct['publisherLocation'], 
                    journalStruct['sourceTitle'],
                    journalStruct['yearPublished'], 
                    journalStruct['volume'],
                    journalStruct['issue'], 
                    article['fields'].get('Date', ""),
                    article['fields'].get('Pages', ""), 
                    article['fields'].get('DOI', ""),
                    article['fields'].get('PMID', ""), 
                    article['fields'].get('PMCID', ""),
                    article['fields'].get('ISSN', ""), 
                    article['fields'].get('URL', ""),
                    article['fields'].get('Journal Impact Factor', ""),
                    article['fields'].get('Peer Reviewed / Juried?', ""),
                    article['fields'].get('Source of Data', ""),
                    article['fields'].get('AACSB: Professional Practice Standards or Public Policy', ""),
                    article['fields'].get('AACSB: Scholarly Type', ""),
                    article['fields'].get('Journal Quality', ""),
                    article['fields'].get('Activity Considered Community Engagement/Community-Engaged Scholarship?', ""),
                    article['fields'].get('Reporting Academic Year ', ""),
                    journalStruct["status"], 
                    bestStatus.get('term', ""), 
                    bestStatus.get('year', ""), 
                    bestStatus.get('termid', ""),
                    citationResponse
                ], test_mode=test_mode)
    
    if totalArticlesUpdated != 0:
        print(f"{pantherID}: {totalArticlesUpdated}")

# Delete articles no longer in Panther180
db_utils.execute_stored_proc("[Panther180].[SP_D_JOURNAL_ARTICLES_NO_LONGER_IN_PANTHER180]", test_mode=test_mode)

print(f"\nTotal Faculty: {totalFacultyCount}")
print(f"Total Articles Imported: {totalArticleCount}")
print(f"Articles Missing: {article_missing_count}")
print(f"Articles Requiring Update: {last_updated_count}")

db_utils.close_database_connection()
