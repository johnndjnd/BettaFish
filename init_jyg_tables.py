import pymysql

create_note_sql = """
CREATE TABLE IF NOT EXISTS jiuyangongshe_note (
    id INT AUTO_INCREMENT PRIMARY KEY,
    note_id VARCHAR(64) NOT NULL UNIQUE,
    title TEXT,
    content TEXT,
    publish_time VARCHAR(64),
    author_name VARCHAR(255),
    url VARCHAR(255),
    like_count VARCHAR(64) DEFAULT '0',
    reply_count VARCHAR(64) DEFAULT '0',
    share_count VARCHAR(64) DEFAULT '0',
    source_keyword VARCHAR(255),
    create_time BIGINT,
    last_modify_time BIGINT,
    INDEX (note_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

create_comment_sql = """
CREATE TABLE IF NOT EXISTS jiuyangongshe_comment (
    id INT AUTO_INCREMENT PRIMARY KEY,
    comment_id VARCHAR(64) NOT NULL UNIQUE,
    note_id VARCHAR(64) NOT NULL,
    content TEXT,
    publish_time VARCHAR(64),
    author_name VARCHAR(255),
    like_count VARCHAR(64) DEFAULT '0',
    reply_count VARCHAR(64) DEFAULT '0',
    create_time BIGINT,
    last_modify_time BIGINT,
    INDEX (comment_id),
    INDEX (note_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

try:
    conn = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='2514394449..', database='test')
    cursor = conn.cursor()
    cursor.execute(create_note_sql)
    cursor.execute(create_comment_sql)
    conn.commit()
    print("Tables created successfully!")
    conn.close()
except Exception as e:
    print("Error:", e)
