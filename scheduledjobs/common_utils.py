import argparse
import pyodbc
from datetime import datetime

class DatabaseUtils:
    """
    Utility class to manage database connections, execute stored procedures, and closing connections.
    """
    def __init__(self, destination, debug):
        """
        Initializes the DatabaseUtils object with a specific database destination.
        """
        self.connection = None
        self.cursor = None
        self.destination = destination
        self.debug = debug
        
    def get_database_connection(self):
        """ 
        Establishes a database connection and returns the connection and cursor.
        """
        if self.destination == 'prod':
            dsn = 'DRIVER={ODBC Driver 17 for SQL Server};SERVER=cob-campusdb.ad.fiu.edu;DATABASE=campusedge'
        else:
            dsn = 'DRIVER={ODBC Driver 17 for SQL Server};SERVER=cob-campusdbdev.ad.fiu.edu;DATABASE=campusedge'
        username = 'campusedge'
        password = 'CBAte@mCF'
        try:
            self.connection = pyodbc.connect(dsn, user=username, password=password)
            self.cursor = self.connection.cursor()
            if self.debug:
                print(f'Connection successful..')
            print(f"Import started at {datetime.now()}")
        except pyodbc.Error as e:
            print(f'Connection failed: {e}')
            exit()
    
    def close_database_connection(self):
        """
        Closes the database connection and cursor.
        """
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        print(f"Import stopped at {datetime.now()}")
    
    def execute_stored_proc(self, procedure, params=[], test_mode=False):
        """ Function to execute stored procedures that do not return a result set. """
        if test_mode:
            print(f"Test mode: Would execute stored procedure '{procedure}' with parameters {params}")
        else:
            param_placeholder = ','.join('?' for _ in params)
            sql = f"EXEC {procedure} {param_placeholder}"
            self.cursor.execute(sql, params)
            self.connection.commit()

def parse_arguments():
    """
    Parses command-line arguments to control script execution.
    """
    parser = argparse.ArgumentParser(description="Process journal articles.")
    parser.add_argument('--destination', choices=['dev', 'prod'], default='dev', help='Deployment destination')
    parser.add_argument('--debug', choices=['yes', 'no'], default='yes', help='Enable or disable debug messages')
    parser.add_argument('--test', choices=['yes', 'no'], default='yes', help='Enable or disable test mode')
    return parser.parse_args()
