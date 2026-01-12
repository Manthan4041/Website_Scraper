from flask import Flask, render_template, jsonify, request, redirect, session, g
from flask_cors import CORS
from datetime import datetime
import sqlite3
import os
import jwt
import secrets
import functools
import warnings
# Suppress SSL warnings
warnings.filterwarnings('ignore', message='.*urllib3.*')

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
CORS(app, supports_credentials=True)

# Database setup
DB_NAME = 'events.db'

def init_db():
    """Initialize the database with events and emails tables"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Events table
    c.execute('''CREATE TABLE IF NOT EXISTS events
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT NOT NULL,
                  description TEXT,
                  date TEXT,
                  time TEXT,
                  venue TEXT,
                  image_url TEXT,
                  event_url TEXT UNIQUE,
                  source TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # Emails table
    c.execute('''CREATE TABLE IF NOT EXISTS emails
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  email TEXT NOT NULL,
                  event_id INTEGER,
                  event_url TEXT,
                  opt_in BOOLEAN DEFAULT 1,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (event_id) REFERENCES events(id))''')
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  email TEXT NOT NULL UNIQUE,
                  password_hash TEXT NOT NULL,
                  name TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    conn.commit()
    conn.close()

def get_authenticated_user_id():
    """
    Get the authenticated user ID from a trusted source (session or JWT).
    Returns None if user is not authenticated.
    """
    # First, try to get from session (trusted source)
    if 'user_id' in session:
        return session['user_id']
    
    # Alternative: Get from JWT token in Authorization header (trusted source)
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        token = auth_header[7:]  # Remove 'Bearer ' prefix
        try:
            # Decode JWT token (using secret key from app config)
            payload = jwt.decode(token, app.secret_key, algorithms=['HS256'])
            return payload.get('user_id')
        except jwt.InvalidTokenError:
            return None
    
    return None

def require_auth(f):
    """
    Decorator to enforce authentication before route processing.
    Sets g.authenticated_user_id for use in route handlers.
    """
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        # Enforce authentication BEFORE any request processing
        authenticated_user_id = get_authenticated_user_id()
        
        if authenticated_user_id is None:
            return jsonify({'error': 'Unauthorized'}), 401
        
        # Store authenticated user ID in Flask's g object (trusted source)
        g.authenticated_user_id = authenticated_user_id
        
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')

@app.route('/api/events')
def get_events():
    """Get all events from the database"""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''SELECT id, title, description, date, time, venue, image_url, event_url, source
                 FROM events ORDER BY date ASC, time ASC''')
    
    events = []
    for row in c.fetchall():
        events.append({
            'id': row[0],
            'title': row[1],
            'description': row[2],
            'date': row[3],
            'time': row[4],
            'venue': row[5],
            'image_url': row[6],
            'event_url': row[7],
            'source': row[8]
        })
    
    conn.close()
    return jsonify(events)

@app.route('/api/email', methods=['POST'])
def submit_email():
    """Handle email submission and redirect to event URL"""
    data = request.json
    email = data.get('email')
    event_url = data.get('event_url')
    opt_in = data.get('opt_in', False)
    
    if not email or not event_url:
        return jsonify({'error': 'Email and event URL are required'}), 400
    
    # Save email to database
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Get event_id if exists
    c.execute('SELECT id FROM events WHERE event_url = ?', (event_url,))
    event_row = c.fetchone()
    event_id = event_row[0] if event_row else None
    
    c.execute('''INSERT INTO emails (email, event_id, event_url, opt_in)
                 VALUES (?, ?, ?, ?)''', (email, event_id, event_url, opt_in))
    
    conn.commit()
    conn.close()
    
    # Redirect to original event URL
    return jsonify({'redirect_url': event_url})

@app.route('/api/scrape', methods=['POST'])
def manual_scrape():
    """Manually trigger event scraping"""
    try:
        from scraper import EventScraper
        scraper = EventScraper()
        new_events = scraper.scrape_all()
        return jsonify({'message': f'Scraped {new_events} new events', 'count': new_events})
    except Exception as e:
        return jsonify({'error': f'Scraping failed: {str(e)}'}), 500

@app.route('/api/users/<int:user_id>/profile', methods=['GET', 'PUT'])
@require_auth
def user_profile(user_id):
    """
    Secure user profile endpoint that prevents user impersonation.
    
    Security measures:
    1. Authentication is enforced BEFORE any processing (via @require_auth decorator)
    2. User ID is obtained only from trusted source (session/JWT via g.authenticated_user_id)
    3. User ID from URL parameter is NOT trusted
    4. Authorization check ensures authenticated user can only access their own profile
    5. Returns 401 if not authenticated, 403 if authenticated but unauthorized
    """
    # Authorization check happens BEFORE any business logic or database calls
    # Compare route parameter (untrusted) with authenticated user ID (trusted source)
    authenticated_user_id = g.authenticated_user_id  # From trusted source (session/JWT)
    
    if authenticated_user_id != user_id:
        # Authenticated user is trying to access another user's resource
        return jsonify({'error': 'Forbidden'}), 403
    
    # Only reach here if user is authenticated and authorized
    # Now perform business logic/database operations
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    if request.method == 'GET':
        # Get user profile
        c.execute('SELECT id, email, name, created_at FROM users WHERE id = ?', (authenticated_user_id,))
        user_row = c.fetchone()
        conn.close()
        
        if not user_row:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'id': user_row[0],
            'email': user_row[1],
            'name': user_row[2],
            'created_at': user_row[3]
        })
    
    elif request.method == 'PUT':
        # Update user profile
        data = request.json
        name = data.get('name') if data else None
        
        # Note: We do NOT trust userId from request body - we use authenticated_user_id
        c.execute('UPDATE users SET name = ? WHERE id = ?', (name, authenticated_user_id))
        conn.commit()
        conn.close()
        
        return jsonify({'message': 'Profile updated successfully'})

if __name__ == '__main__':
    init_db()
    
    # Initial scrape (with error handling)
    print("Running initial scrape...")
    try:
        from scraper import EventScraper
        scraper = EventScraper()
        new_events = scraper.scrape_all()
    except Exception as e:
        print(f"Warning: Scraping failed due to: {e}")
        print("Continuing with sample events...")
        new_events = 0
    
    # If no events were scraped, add sample events for demonstration
    if new_events == 0:
        print("No events found from scraping. Adding sample events...")
        try:
            from add_sample_events import add_sample_events
            add_sample_events()
        except Exception as e:
            print(f"Could not add sample events: {e}")
    
    # Setup scheduler for automatic updates (with error handling)
    try:
        from scheduler import setup_scheduler
        setup_scheduler()
    except Exception as e:
        print(f"Warning: Scheduler setup failed: {e}")
        print("App will continue without automatic updates")
    
    print("\n" + "="*50)
    print("Sydney Events Website is running!")
    print("Open http://localhost:5000 in your browser")
    print("="*50 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=5001)
