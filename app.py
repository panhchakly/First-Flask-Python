import redis
import datetime
# mysql-connector-python
import mysql.connector
from flask_session import Session
from flask import Flask, render_template, session, redirect, url_for, request
app = Flask(__name__)

# configure MySQL connection
db_connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="flask_app_db"
)
# configure Redis connection
session_redis = app.config.get('SESSION_REDIS') or redis.StrictRedis(host='localhost', port=6379, db=0)

@app.route('/db-test')
def db_test():
    cursor = db_connection.cursor()
    cursor.execute("SELECT DATABASE();")
    database_name = cursor.fetchone()[0]
    return f"Connected to database: {database_name}"


@app.route('/set-session/<username>')
def set_session(username):
    session['username'] = username
     # Invalidate Redis cache
    session_redis.delete('users')
    return f"Session set for user: {username}"

@app.route('/get-session')
def get_session():
    username = session.get('username', 'Guest')
    return f"Current session user: {username}"

@app.route('/clear-session')
def clear_session():
    session.pop('username', None)
    # Invalidate Redis cache
    session_redis.delete('users')
    return "Session cleared"

# Define routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/users')
def users():
    user_list = session_redis.get('users')
    print("Fetched from Redis:", user_list)
    if not user_list:
        current_user = session.get('username', 'Guest')
        print(f"Current session user: {current_user}")
        if(current_user == 'Guest'):
            return redirect(url_for('set_session', username='GuestUser'))
        elif(current_user == "Admin"):
            # If current user is Admin, show all users
            cursor = db_connection.cursor()
            cursor.execute("SELECT username, gender, birth_of_day, role FROM users ORDER BY id DESC;")
        else:
            # If not Admin, show only the current user's data
            cursor = db_connection.cursor()
            cursor.execute("SELECT username, gender, birth_of_day, role FROM users WHERE username=%s ORDER BY id DESC;", (current_user,))
        users = cursor.fetchall()
        user_list = [{'username': u[0], 'gender': u[1], 'birth_of_day': u[2], 'role': u[3]} for u in users]
        # Store in Redis for future requests
        session_redis.set('users', str(user_list))
    else:
        user_list = eval(user_list.decode('utf-8'))  # Convert string back to list

    return render_template('users.html', users=user_list)

# Post create user form handling would go here
@app.route('/create-user', methods=['POST'])
def create_user():
    username = request.form['username']
    gender = request.form['gender']
    birth_of_day = request.form['birth_of_day']
    role = request.form['role']
    cursor = db_connection.cursor()
    cursor.execute("INSERT INTO users (username, gender, birth_of_day, role) VALUES (%s, %s, %s, %s);",
                   (username, gender, birth_of_day, role))
    db_connection.commit()
    # Invalidate Redis cache
    session_redis.delete('users')
    return redirect(url_for('users'))

# Configure session to use Redis 
app.config['SESSION_TYPE'] = 'redis'
app.config['SESSION_REDIS'] = session_redis
Session(app)

if __name__ == '__main__':
    app.run(debug=True)
