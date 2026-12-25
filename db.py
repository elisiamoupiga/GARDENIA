import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',            # à adapter si nécessaire
        password='',            # ton mot de passe MySQL ici si tu en as un
        database='Gardenia'
    )
