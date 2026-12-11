import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    connection = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        port=int(os.getenv("MYSQL_PORT", "4000")),
        database=os.getenv("MYSQL_DATABASE"),
        ssl_ca=os.getenv("MYSQL_SSL_CA"),
        ssl_verify_cert=True
    )
    return connection