"""
Utility script to add sample events for testing purposes.
Run this if scraping doesn't return results initially.
"""

import sqlite3
from datetime import datetime, timedelta

def add_sample_events():
    """Add sample Sydney events to the database"""
    conn = sqlite3.connect('events.db')
    c = conn.cursor()
    
    # Sample events
    sample_events = [
        {
            'title': 'Sydney Opera House Concert',
            'description': 'Experience world-class performances at the iconic Sydney Opera House. Featuring classical and contemporary music.',
            'date': (datetime.now() + timedelta(days=5)).strftime('%B %d, %Y'),
            'time': '7:00 PM',
            'venue': 'Sydney Opera House, Circular Quay',
            'image_url': '',
            'event_url': 'https://www.sydneyoperahouse.com/events',
            'source': 'Sample'
        },
        {
            'title': 'Sydney Food & Wine Festival',
            'description': 'Join us for a celebration of Sydney\'s finest food and wine. Featuring local chefs and winemakers.',
            'date': (datetime.now() + timedelta(days=10)).strftime('%B %d, %Y'),
            'time': '12:00 PM',
            'venue': 'Hyde Park, Sydney CBD',
            'image_url': '',
            'event_url': 'https://www.eventbrite.com.au',
            'source': 'Sample'
        },
        {
            'title': 'Harbour Bridge Climb Experience',
            'description': 'Climb the famous Sydney Harbour Bridge and enjoy breathtaking views of the city and harbour.',
            'date': (datetime.now() + timedelta(days=3)).strftime('%B %d, %Y'),
            'time': '9:00 AM',
            'venue': 'Sydney Harbour Bridge',
            'image_url': '',
            'event_url': 'https://www.bridgeclimb.com',
            'source': 'Sample'
        },
        {
            'title': 'Bondi Beach Music Festival',
            'description': 'A day of live music, food trucks, and beach vibes at the world-famous Bondi Beach.',
            'date': (datetime.now() + timedelta(days=14)).strftime('%B %d, %Y'),
            'time': '2:00 PM',
            'venue': 'Bondi Beach, Sydney',
            'image_url': '',
            'event_url': 'https://www.facebook.com/events',
            'source': 'Sample'
        },
        {
            'title': 'Art Gallery of NSW Exhibition',
            'description': 'Contemporary art exhibition featuring works from Australian and international artists.',
            'date': (datetime.now() + timedelta(days=7)).strftime('%B %d, %Y'),
            'time': '10:00 AM',
            'venue': 'Art Gallery of NSW, The Domain',
            'image_url': '',
            'event_url': 'https://www.artgallery.nsw.gov.au',
            'source': 'Sample'
        },
        {
            'title': 'Sydney Markets Food Tour',
            'description': 'Explore Sydney\'s vibrant food scene with a guided tour of local markets and eateries.',
            'date': (datetime.now() + timedelta(days=6)).strftime('%B %d, %Y'),
            'time': '11:00 AM',
            'venue': 'Paddy\'s Markets, Haymarket',
            'image_url': '',
            'event_url': 'https://www.timeout.com/sydney',
            'source': 'Sample'
        }
    ]
    
    added_count = 0
    for event in sample_events:
        try:
            # Check if event already exists
            c.execute('SELECT id FROM events WHERE event_url = ?', (event['event_url'],))
            if c.fetchone():
                continue  # Skip duplicates
            
            # Insert new event
            c.execute('''INSERT INTO events 
                         (title, description, date, time, venue, image_url, event_url, source)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                      (event['title'], event['description'], event['date'], 
                       event['time'], event['venue'], event['image_url'], 
                       event['event_url'], event['source']))
            added_count += 1
        except Exception as e:
            print(f"Error adding sample event: {e}")
            continue
    
    conn.commit()
    conn.close()
    
    print(f"Added {added_count} sample events to the database")
    return added_count

if __name__ == '__main__':
    add_sample_events()
