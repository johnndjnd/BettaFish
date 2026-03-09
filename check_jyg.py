import pymysql
try:
    conn = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='2514394449..', database='test')
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES LIKE 'jiuyangongshe%'")
    rows = cursor.fetchall()
    print("Tables found:", rows)
    conn.close()
except Exception as e:
    print("Error:", e)
