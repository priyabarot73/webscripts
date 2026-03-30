# fixtimeouts.py
# Originally written by Alejandro Martinez
# Modified by: Arijit Sengupta
# Takes a list of PANTHER_IDs and ACTIVITY_IDs and retrieves citation information from the Faculty180 API
# And then sends the citation information to the CitationAPI to get the citation in APA format
# The citation information is then written to a new Excel file called FixedTimeouts.xlsx


import pandas as pd
import requests
import json
import os
from bs4 import BeautifulSoup

#check if key exists in dictionary and return value or default value
def getValue(dictionary, key, default=""):
    return dictionary.get(key, default)

#paths to input and output files
folderPath = '.'
inputFilePath = os.path.join(folderPath, 'test3.xlsx')
outputFilePath = os.path.join(folderPath, 'TestOutput3.xlsx')

#read timeouts.xlsx
df = pd.read_excel(inputFilePath)

#token for API
token = "7e4c67c4cec0d3dfafa3843cfdfb6606aa0a1d3c"

#empty list for output
outputData = []

#process each row in input data
for index, row in df.iterrows():
    pantherId = row['PANTHER_ID']
    if len(str(pantherId)) < 7:
        pantherId = "0" + str(pantherId)
    activityId = row['ACTIVITY_ID']

    #initialize citationResponse
    citationResponse = ""

    #GET request to API
    url = f"https://faculty180.interfolio.com/api.php/activities_details/-21?data=detailed&userlist={pantherId}&type=Article&token={token}&activityclassificationpull=414,48,349,-19,-16,483,81,2647"
    response = requests.get(url)
    responseText = response.text

    #pruint text for debugging
    #print("Response Content:", responseText)
    #print("Response Content:", responseText)

    try:
        citationInformation = response.json()

        #iterating over results list
        for resultItem in citationInformation['results']['-21']:
            if activityId == resultItem['activityid']:
                result = resultItem
                dateCreated = result['date_created']
                lastUpdated = result['last_updated']

                journal = getValue(result['fields'], "Journal")
                title = getValue(result['fields'], "Title").replace("&lt;p&gt;", "").replace("&lt;/p&gt;", "")
                year = getValue(result['fields'], "Year")
                volume = getValue(result['fields'], "Volume")
                issue = getValue(result['fields'], "Issue")
                date = getValue(result['fields'], "Date")
                pages = getValue(result['fields'], "Pages")
                doi = getValue(result['fields'], "DOI")
                pmid = getValue(result['fields'], "PMID")
                pmcid = getValue(result['fields'], "PMCID")
                issn = getValue(result['fields'], "ISSN")
                articleUrl = getValue(result['fields'], "URL")
                impactFactor = getValue(result['fields'], "Journal Impact Factor")
                peerReview = getValue(result['fields'], "Peer Reviewed / Juried?")
                dataSource = getValue(result['fields'], "Source of Data")
                aacsbProfessionalPractice = getValue(result['fields'], "AACSB: Professional Practice Standards or Public Policy")
                aacsbScholarlyType = getValue(result['fields'], "AACSB: Scholarly Type")
                journalQuality = getValue(result['fields'], "Journal Quality")
                communityEngagement = getValue(result['fields'], "Activity Considered Community Engagement/Community-Engaged Scholarship?")
                reportingAcademicYear = getValue(result['fields'], "Reporting Academic Year ")

                #determine best status
                if 'status' in result:
                    bestStatus = max(result['status'], key=lambda x: (x['termid'], x['status']))
                    statusTerm = bestStatus['term']
                    statusYear = bestStatus['year']
                    statusTermId = bestStatus['termid']
                    status = bestStatus['status']
                else:
                    statusTerm = ""
                    statusYear = ""
                    statusTermId = ""
                    status = ""

                #build journalStruct
                journalStruct = {
                    "format": "Article",
                    "publisherLocation": journal,
                    "sourceTitle": title,
                    "yearPublished": year,
                    "volume": volume,
                    "issue": issue,
                    "authors": []
                }

                if 'coauthors' in result:
                    for key, coauthor in result['coauthors'].items():
                        journalStruct['authors'].append({
                            "firstName": coauthor.get('firstname', ""),
                            "middleName": coauthor.get('middleinitial', ""),
                            "lastName": coauthor.get('lastname', "")
                        })

                #make POST request to citationAPI
                #citationUrl = "http://localhost:5057/citation" #this is the old API
                citationUrl = "https://citationapi.fiu.edu/api/citation" #this is the new API
                headers = {"Content-Type": "application/json"}

                #Print JSON data being sent
                print("Sending JSON data:")
                print(json.dumps(journalStruct, indent=4))

                #send POST request
                response = requests.post(citationUrl, headers=headers, data=json.dumps(journalStruct))

                #if response is successful
                if response.status_code == 200:
                    citationResponse = response.text

                    #print HTML response for debugging
                    print("HTML Response:")
                    print(citationResponse)
                    
                    #extracting author name and publication title using BeautifulSoup for debugging
                    soup = BeautifulSoup(citationResponse, 'html.parser')
                    author = soup.find('p').text.strip()
                    title = soup.find('i').text.strip()
                    
                    print("Author:", author)
                    print("Title:", title)
                    
                else:
                    citationResponse = "Error: " + response.text
                    print(citationResponse)
                    
    except json.decoder.JSONDecodeError as e:
        print("Error decoding JSON:", e)
        citationResponse = "Error: " + responseText

    #prepare data to write to FixedTimeouts.xlsx
    outputRow = {
        'PANTHER_ID': pantherId,
        'ACTIVITY_ID': activityId,
        'ARTICLE_CITATION': citationResponse
    }

    outputData.append(outputRow)

#create DataFrame from output data and write to FixedTimeouts.xlsx
outputDf = pd.DataFrame(outputData)
outputDf.to_excel(outputFilePath, index=False)
