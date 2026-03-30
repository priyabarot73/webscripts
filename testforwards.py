"""
testforwards.py
Python job to test the forwards from NNSE

Originally created by Manish Tupuda
Updated by Jit Sengupta

Please contact mtupuda@fiu.edu or asengupt@fiu.edu if there are any issues
Run with -h to see options
"""

import requests
import argparse
from openpyxl import load_workbook

def parseargs():
    parser = argparse.ArgumentParser(description="""
    Generate the results of accessing a list of forwards. Specify a file in which
    the first column has the source, the second column has the forward destination.
    
    This code will fill the 3rd column with the result of the test.
    """
    )
    parser.add_argument("-v", "--verbose", help="increase output verbosity",
                    action="store_true")
    parser.add_argument("filename", help="The name of the excel file with the forward list")
    return parser.parse_args()

def checkurl(url)->str:
    headers = {
        'User-Agent': 'Chrome/96.0.4664.45'
    }

    try:
        response = requests.get(url, headers=headers, timeout=10, allow_redirects=True, verify=False)

        page_content = response.text

        # Check for specific content within the page
        if "FIU BUSINESS 404 PAGE" in page_content:
            return " 404 "
        elif response.status_code == 200:
            return "ok"
        elif response.status_code == 404:
            return "404"
        else:
            return f"Not working (Status: {response.status_code})"
    except requests.RequestException as e:
        return f"Error/Timeout ({str(e)})"

def checkRedirect(url, redirect)->str:
    headers = {
        'User-Agent': 'Chrome/96.0.4664.45',
        'Content-type': 'application/json; charset=utf-8',
        'Accept': '*/*',
        'x-api-key': 'f6384590-8777-402a-819d-c7baa691e44d'
    }
    data = {"requestUrl": url}

    try:
        response = requests.post('https://api.httpstatus.io/v1/status',headers=headers,json=data)
        if response.status_code == 200:
            apiresponse = response.json()['response']
            if 'chain' in apiresponse.keys():
                chain = apiresponse['chain']
                l = len(chain)
                if l > 0:
                    final = chain[l-1]
                    if final['statusCode'] == 200:
                        if final['url'] == redirect:
                            return "Redirect ok"
                        else:
                            return "Redirect found but not matched"
                    else:
                        return f"Redirect URL not valid: code {final['statusCode']}"
                else:
                    return "No redirect found"
            else:
                return f"Likely DNS Error: {apiresponse}"
        else: 
            return "API call error"
    except requests.RequestException as e:
        return f"Error/Timeout ({str(e)})"

if __name__ == '__main__':

    # Disable SSL/TLS warnings
    requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)

    args = parseargs()
    debug = args.verbose
    filename = args.filename

    # Load the Excel workbook
    workbook = load_workbook(filename)
    sheet = workbook.active

    # Assuming the URLs are in column A, starting from row 2 (because the first row has headings)
    for row in range(2, sheet.max_row + 1):
        url = sheet.cell(row=row, column=1).value.strip()  # Trim whitespace

        redirect = sheet.cell(row=row, column=2).value.strip()
        # Add the scheme if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        if not redirect.startswith(('http://', 'https://')):
            redirect = 'https://' + redirect

        # First check to see if the destination is valid
        response = checkurl(redirect)
        sheet.cell(row=row, column=3).value = response
        # Feedback to console
        print(f"Checked {redirect} - Result: {sheet.cell(row=row, column=3).value}")

        # Now check if the redirect is good
        response = checkRedirect(url, redirect)
        sheet.cell(row=row,column=4).value = response

        print(f"Checked {url} - Result: {sheet.cell(row=row, column=4).value}")

        # Save the workbook with the results
        workbook.save(filename)
