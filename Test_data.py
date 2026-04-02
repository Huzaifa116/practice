import ping3
import mysql.connector  # To connect with MySQL
from flask import Flask, render_template
from datetime import datetime

app = Flask(__name__)

# Establish the connection
def get_db_connection():
    return mysql.connector.connect(
        host='leopardscourier.net.pk',
        database='ai',
        user='root',
        password='Le0p@nline2007'
    )

# Function to fetch server data from the MySQL database
def fetch_servers_from_db():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)  # Fetch as dictionary for easier key access
    query = "select * from ai.incoming_booking_ai_8 WHERE book_date = CURDATE() -INTERVAL 1 DAY ; "
    cursor.execute(query)
    servers = cursor.fetchall()
    cursor.close()
    connection.close()
    return servers

# Function to check server status using ping3
def check_server_status(ip):
    """Check the status of a server given its IP address."""
    response = ping3.ping(ip)
    return "Up" if response else "Down"

@app.route('/')
def index():
    # Fetch server data from the database
    server_data_from_db = fetch_servers_from_db()

    server_data = []
    down_pools = {}  # Dictionary to keep track of pools where ALL servers are down
    all_pools_down = False  # Flag to check if all pools are down
    
    # Process server data from the database
    for server in server_data_from_db:
        category = server['Category']
        ip = server['IP Address']
        status = check_server_status(ip)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        server_data.append((category, ip, status, timestamp))

        # Initialize pool status if not already present
        if category not in down_pools:
            down_pools[category] = {'down_count': 0, 'total_count': 0}
        
        # Update pool counts
        down_pools[category]['total_count'] += 1
        if status == "Down":
            down_pools[category]['down_count'] += 1

    # Check for pools that are completely down
    for pool, counts in down_pools.items():
        if counts['down_count'] == counts['total_count']:
            all_pools_down = True

    return render_template('index.html', server_data=server_data, down_pools=down_pools, all_pools_down=all_pools_down)

if __name__ == '__main__':
    app.run(debug=True)
