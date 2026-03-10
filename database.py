import mysql.connector
def get_db_connection():
    connection= mysql.connector.connect(host="localhost",
                                        user="root",
                                        password="", #XAMPP default password is empty
                                        database="focus_app")
    return connection 