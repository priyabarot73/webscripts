import os
import openpyxl


def read_excel_and_create_conf(filename):
    # Load the workbook and the sheet
    wb = openpyxl.load_workbook(filename)
    sheet = wb.active

    # Determine the path to the Downloads directory
    if os.name == 'nt':  # Windows
        downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')
    else:
        downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')

    # Create a 'config files' directory inside Downloads
    conf_directory = os.path.join(downloads_path, 'config files')
    if not os.path.exists(conf_directory):
        os.makedirs(conf_directory)

    # Read data starting from the second row
    for row in sheet.iter_rows(min_row=2, max_row=sheet.max_row, min_col=1, max_col=2, values_only=True):
        domain = row[0]
        redirect_url = row[1]

        # Extract subdomain from domain
        subdomain = domain.split('.')[0]

        conf_filename = os.path.join(conf_directory, f"{subdomain}.conf")

        content = f"""<VirtualHost *:80>
    ServerName {domain}
    RedirectPermanent / {redirect_url}
</VirtualHost>
"""
        with open(conf_filename, 'w') as f:
            f.write(content)

        print(f"Configuration for {domain} written to {conf_filename}")


if __name__ == "__main__":
    excel_file = input("Enter the path to your Excel file: ")
    read_excel_and_create_conf(excel_file)
