"""
GenerateRedirects.py
Python job to generateredirects in .htaccess based on API
as well as partial config file with hardcoded redirects.

Built to run as a cron job every morning

Originally created by Priya Barot
Updated by Jit Sengupta

Please contact pbarot@fiu.edu or asengupt@fiu.edu if there are any issues
Run with -h to see options
"""

import requests
import json
import argparse
import datetime
import os
import csv
from openpyxl import Workbook, load_workbook, utils

def parseargs():
    parser = argparse.ArgumentParser(description="""
    Consolidate static redirects and dynamic redirects into a single .htaccess file.

    Uses an Excel (old process) OR CSV file (current process) with static redirects. 
    Excel file processing being retained only for the time being. The static redirects should
    have just two columns - the first column should have the source (redirect from)
    and destination (redirect to). Please ensure the Excel document is
    sorted and checked for duplicates.
    """
    )
    parser.add_argument("-d", "--directory", help="Name of directory to read config file, defaults to /data/cascade",
        type=str, default='/data/cascade')
    parser.add_argument("-o", "--output", help="Name of the file to output to. Defaults to .htaccess in the same folder as config file",
        type=str, default='.htaccess')
    parser.add_argument("-v", "--verbose", help="increase output verbosity",
                    action="store_true")
    parser.add_argument("filename", help="""The name of the redirect Excel/CSV file to process.
        Do not specify directory here, use -d to provide the directory info.""")
    return parser.parse_args()

if __name__ == '__main__':
    
    # Initialize the Bard API with the access token
    # Pick one - designed the classes so they work similarly

    args = parseargs()
    debug = args.verbose
    directory = args.directory
    filename = args.filename
    output = args.output

    # Default error message when there is an exception
    result = "File read/write issue"
    header = """
# DO NOT MANUALLY MODIFY. CHECK WITH WEB ADMINS
# IF ADDITIONAL REDIRECTS NEED TO BE ADDED OR UPDATED

ErrorDocument 404 /404.html
RewriteEngine On

RewriteCond %{REQUEST_URI}  (?i)expert-guides\.cfm$
RewriteCond %{QUERY_STRING} (?i)Emp=(.+)$ 
RewriteRule ^(.*)$ /about/directory/profile/%1? [R=301,L]
"""

    footer = """

RewriteCond %{ENV:REDIRECT_STATUS} ^$
RewriteCond %{QUERY_STRING} ^id=(.+)$
RewriteRule ^about/directory/profile/$ /about/directory/profile/%1? [R=301,L]


RewriteCond %{REQUEST_FILENAME} !-f
RewriteCond %{REQUEST_FILENAME} !-d
RewriteRule ^about/directory/profile/([^/]+)/?$   /about/directory/profile/?id=$1 [QSA]

RedirectMatch 301 "^(.*)/(.+)\.cfm$" "$1/"
"""
    
    # Fetch data from API
    try:
        url = "https://cobapi.fiu.edu/v1/API/allFacultyNames/"
        response = requests.get(url)
        data = response.json()

        if 'faculty' in data:
            expertguidelinks = ""

            for faculty in data['faculty']:
                employeeID = faculty['employeeID']
                urlName = faculty['profile_url']
                expertguidelinksloop = f'RedirectMatch 301 "(?i)^/{urlName}" "/about/directory/profile/{employeeID}"'
                expertguidelinks += expertguidelinksloop + "\n"

            os.chdir(directory)
            filePath = args.filename
            # With is a good practice, but it does block the file exceptions
            # But I leave it the way it is, but changing the default error message
            #with open(filePath, 'r') as file:
            #    message = file.read()
            if filePath.endswith('.csv'):
                wb = Workbook()
                sheet = wb.active

                with open(filePath) as f:
                    reader = csv.reader(f)
                    for row in reader:
                        sheet.append(row)

            elif filePath.endswith('.xlsx'):
                # Open the workbook and sheet
                wb = load_workbook(filename = filePath)
                # We are going to focus on provided sheet
                sheet = wb['Redirects']
            else:
                print('Sorry, We can only use a .csv or .xlsx file.')
                exit(1)


            for row in range(2, sheet.max_row+1):
                source_cell = 'A' + str(row)
                dest_cell = 'B' + str(row)

                source = sheet[source_cell].value
                dest = sheet[dest_cell].value
                expertguidelinks += f'RedirectMatch 301 "(?i)^{source}" "{dest}"\n'

            index = f"""# AUTOMATICALLY GENERATED AT {datetime.datetime.now()}
{header}

{expertguidelinks}

{footer}
"""

            if debug:
                print(index)

            filePath2 = args.output
            with open(filePath2, 'w') as file:
                file.write(index)

            result = "Successfully processed redirects"
        else:
            result = "Redirect processing unsuccessful. No faculty found"
    except Exception as e:
        if debug:
            result = f'Error: {str(e)} {e.message if hasattr(e, "message") else ""}'
            raise e

    print(f'{result} at {datetime.datetime.now()}')
