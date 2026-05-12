import sqlite3
from datetime import datetime

class Company_DB:
    def __init__(self, db_file):
        """
        Инициализация соединения с бд
        """
        self.db_file = db_file

    def add_user(self, username, password, department, first_name, last_name, key):
        """
        Регистрация нового пользователя
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        cursor.execute("INSERT INTO users (username, password, first_name, last_name, created_at, last_login, last_logout, department, access_level, key) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (username, password, first_name, last_name, datetime.now().isoformat(), "", "", department, self.get_access_level(key), key))
        
        conn.commit()
        return conn.close()
        
    def exists_user(self, username):
        """
        Проверяем наличие пользователя в бд
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        result = cursor.execute("SELECT `id` FROM `users` WHERE `username` = ?", (username,))
        result = bool(len(result.fetchall()))

        conn.close()
        return result
    
    def login_user(self, username, password):
        """
        Проверяем правильность логина и пароля пользователя
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        result = cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = result.fetchone()
        if user:
            cursor.execute("UPDATE users SET last_login=? WHERE id=?", (datetime.now().isoformat(), user[0]))
            cursor.execute("UPDATE users SET last_logout=? WHERE id=?", (None, user[0]))
            conn.commit()

        conn.close()
        return user
    
    def login_exit(self, username):
        """
        Обновляем время выхода пользователя
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        result = cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = result.fetchone()
        if user:
            cursor.execute("UPDATE users SET last_logout=? WHERE id=?", (datetime.now().isoformat(), user[0]))
            conn.commit()

        conn.close()
        return user
    
    def valid_access(self, key):
        """
        Проверка действительности ключа
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        result = cursor.execute("SELECT `valid_until` FROM `keys` WHERE `key` = ?", (key,))

        res = result.fetchone()

        if res is None:
            conn.close()
            return False
        
        result = cursor.execute("SELECT `count` FROM `keys` WHERE `key` = ?", (key,))

        if result.fetchone()[0] <= 0:
            conn.close()
            return False
        
        result = res[0]
        conn.close()

        now= datetime.now().isoformat()

        now_dt = datetime.fromisoformat(now)
        result_dt = datetime.fromisoformat(result)

        is_before = now_dt < result_dt
        return is_before
    
    def get_access_level(self, key):
        """
        Получение статуса по ключу
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        result = cursor.execute("SELECT `access_level` FROM `keys` WHERE `key` = ?", (key,))
        result = result.fetchone()[0]

        cursor.execute("UPDATE keys SET count = count - 1 WHERE key=?", (key,))
        conn.commit()
        conn.close()
        return result
    
    def get_access_level_user(self, username):
        """
        Получение статуса пользователя
        """
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        result = cursor.execute("SELECT `access_level` FROM `users` WHERE `username` = ?", (username,))
        result = result.fetchone()[0]

        conn.close()
        return result

CompanyDB = Company_DB("LK_project.db")