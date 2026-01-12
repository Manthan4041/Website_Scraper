import sqlite3
from datetime import datetime
import time
import re
import warnings
import os

# Suppress SSL warnings
warnings.filterwarnings('ignore', message='.*urllib3.*')
warnings.filterwarnings('ignore', message='.*NotOpenSSLWarning.*')

# Try to import requests with error handling
try:
    import requests
    from bs4 import BeautifulSoup
    REQUESTS_AVAILABLE = True
except Exception as e:
    REQUESTS_AVAILABLE = False
    print(f"Warning: requests/BeautifulSoup not available: {e}")

class EventScraper:
    def __init__(self, db_name='events.db'):
        self.db_name = db_name
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    def scrape_eventbrite(self):
        """Scrape events from Eventbrite for Sydney"""
        events = []
        if not REQUESTS_AVAILABLE:
            return events
        try:
            # Multiple Eventbrite URLs for Sydney
            urls = [
                "https://www.eventbrite.com.au/d/australia--sydney/all-events/",
                "https://www.eventbrite.com.au/d/australia--sydney/events/",
            ]
            
            for url in urls:
                try:
                    response = requests.get(url, headers=self.headers, timeout=15, allow_redirects=True)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        
                        # Try multiple selectors for Eventbrite
                        selectors = [
                            ('div', re.compile('event-card|listing-card|discover-event', re.I)),
                            ('article', re.compile('event', re.I)),
                            ('div', {'data-testid': re.compile('event', re.I)}),
                        ]
                        
                        event_cards = []
                        for tag, selector in selectors:
                            if isinstance(selector, dict):
                                event_cards = soup.find_all(tag, selector)
                            else:
                                event_cards = soup.find_all(tag, class_=selector)
                            if event_cards:
                                break
                        
                        for card in event_cards[:25]:  # Increased limit
                            try:
                                # Try multiple ways to find title
                                title = None
                                for selector in [('h2',), ('h3',), ('a', {'aria-label': True}), ('div', {'data-testid': re.compile('title', re.I)})]:
                                    elem = card.find(*selector) if len(selector) == 1 else card.find(selector[0], selector[1])
                                    if elem:
                                        title = elem.get_text(strip=True) or elem.get('aria-label', '').strip()
                                        if title:
                                            break
                                
                                if not title:
                                    title_elem = card.find(['h1', 'h2', 'h3', 'h4', 'a'])
                                    title = title_elem.get_text(strip=True) if title_elem else None
                                
                                if not title or len(title) < 5:
                                    continue
                                
                                # Find link
                                link_elem = card.find('a', href=True)
                                event_url = link_elem.get('href', '') if link_elem else ''
                                if event_url and not event_url.startswith('http'):
                                    event_url = 'https://www.eventbrite.com.au' + event_url
                                
                                if not event_url:
                                    continue
                                
                                # Find date
                                date = "TBA"
                                for selector in [('time',), ('div', class_=re.compile('date', re.I)), ('span', class_=re.compile('date', re.I))]:
                                    date_elem = card.find(*selector) if len(selector) == 1 else card.find(selector[0], selector[1])
                                    if date_elem:
                                        date_text = date_elem.get_text(strip=True) or date_elem.get('datetime', '')
                                        if date_text:
                                            date = date_text
                                            break
                                
                                # Find venue
                                venue = "Sydney, Australia"
                                for selector in [('div', class_=re.compile('venue|location', re.I)), ('span', class_=re.compile('venue|location', re.I))]:
                                    venue_elem = card.find(*selector)
                                    if venue_elem:
                                        venue_text = venue_elem.get_text(strip=True)
                                        if venue_text and len(venue_text) > 3:
                                            venue = venue_text
                                            break
                                
                                # Find description
                                description = ""
                                for selector in [('p', class_=re.compile('description|summary', re.I)), ('div', class_=re.compile('description|summary', re.I))]:
                                    desc_elem = card.find(*selector)
                                    if desc_elem:
                                        description = desc_elem.get_text(strip=True)[:250]
                                        if description:
                                            break
                                
                                # Find image
                                image_url = ""
                                img_elem = card.find('img', src=True)
                                if img_elem:
                                    image_url = img_elem.get('src', '') or img_elem.get('data-src', '')
                                    if image_url and not image_url.startswith('http'):
                                        image_url = 'https://www.eventbrite.com.au' + image_url
                                
                                events.append({
                                    'title': title,
                                    'description': description,
                                    'date': date,
                                    'time': '',
                                    'venue': venue,
                                    'image_url': image_url,
                                    'event_url': event_url,
                                    'source': 'Eventbrite'
                                })
                            except Exception as e:
                                continue
                        
                        if events:
                            break  # If we got events from this URL, don't try others
                except Exception as e:
                    continue
                    
        except Exception as e:
            print(f"Error scraping Eventbrite: {e}")
        
        return events
    
    def scrape_humanitix(self):
        """Scrape events from Humanitix for Sydney"""
        events = []
        if not REQUESTS_AVAILABLE:
            return events
        try:
            url = "https://www.humanitix.com/au/sydney/events"
            response = requests.get(url, headers=self.headers, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find event items
                event_items = soup.find_all(['div', 'article'], class_=re.compile('event|card|listing', re.I))
                
                for item in event_items[:20]:
                    try:
                        title_elem = item.find(['h2', 'h3', 'a'], class_=re.compile('title|name', re.I))
                        title = title_elem.get_text(strip=True) if title_elem else None
                        
                        if not title:
                            continue
                        
                        link_elem = item.find('a', href=True)
                        event_url = link_elem.get('href', '') if link_elem else ''
                        if event_url and not event_url.startswith('http'):
                            event_url = 'https://www.humanitix.com' + event_url
                        
                        date_elem = item.find(['time', 'div'], class_=re.compile('date', re.I))
                        date = date_elem.get_text(strip=True) if date_elem else "TBA"
                        
                        venue_elem = item.find(['div', 'span'], class_=re.compile('venue|location', re.I))
                        venue = venue_elem.get_text(strip=True) if venue_elem else "Sydney, Australia"
                        
                        desc_elem = item.find(['p', 'div'], class_=re.compile('description', re.I))
                        description = desc_elem.get_text(strip=True)[:250] if desc_elem else ""
                        
                        img_elem = item.find('img', src=True)
                        image_url = img_elem.get('src', '') or img_elem.get('data-src', '') if img_elem else ""
                        
                        events.append({
                            'title': title,
                            'description': description,
                            'date': date,
                            'time': '',
                            'venue': venue,
                            'image_url': image_url,
                            'event_url': event_url,
                            'source': 'Humanitix'
                        })
                    except Exception:
                        continue
        except Exception as e:
            print(f"Error scraping Humanitix: {e}")
        
        return events
    
    def scrape_eventfinda(self):
        """Scrape events from Eventfinda for Sydney"""
        events = []
        if not REQUESTS_AVAILABLE:
            return events
        try:
            url = "https://www.eventfinda.com.au/whatson/events/sydney"
            response = requests.get(url, headers=self.headers, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                event_items = soup.find_all(['div', 'article'], class_=re.compile('event|listing', re.I))
                
                for item in event_items[:20]:
                    try:
                        title_elem = item.find(['h2', 'h3', 'a'])
                        title = title_elem.get_text(strip=True) if title_elem else None
                        
                        if not title or len(title) < 5:
                            continue
                        
                        link_elem = item.find('a', href=True)
                        event_url = link_elem.get('href', '') if link_elem else ''
                        if event_url and not event_url.startswith('http'):
                            event_url = 'https://www.eventfinda.com.au' + event_url
                        
                        date_elem = item.find(['time', 'span'], class_=re.compile('date', re.I))
                        date = date_elem.get_text(strip=True) if date_elem else "TBA"
                        
                        venue_elem = item.find(['div', 'span'], class_=re.compile('venue|location', re.I))
                        venue = venue_elem.get_text(strip=True) if venue_elem else "Sydney, Australia"
                        
                        desc_elem = item.find(['p', 'div'], class_=re.compile('description|summary', re.I))
                        description = desc_elem.get_text(strip=True)[:250] if desc_elem else ""
                        
                        img_elem = item.find('img', src=True)
                        image_url = img_elem.get('src', '') or img_elem.get('data-src', '') if img_elem else ""
                        
                        events.append({
                            'title': title,
                            'description': description,
                            'date': date,
                            'time': '',
                            'venue': venue,
                            'image_url': image_url,
                            'event_url': event_url,
                            'source': 'Eventfinda'
                        })
                    except Exception:
                        continue
        except Exception as e:
            print(f"Error scraping Eventfinda: {e}")
        
        return events
    
    def scrape_timeout_sydney(self):
        """Scrape events from Time Out Sydney"""
        events = []
        if not REQUESTS_AVAILABLE:
            return events
        try:
            urls = [
                "https://www.timeout.com/sydney/things-to-do/events-in-sydney",
                "https://www.timeout.com/sydney/events",
            ]
            
            for url in urls:
                try:
                    response = requests.get(url, headers=self.headers, timeout=15)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        
                        event_items = soup.find_all(['article', 'div'], class_=re.compile('event|listing|card', re.I))
                        
                        for item in event_items[:20]:
                            try:
                                title_elem = item.find(['h2', 'h3', 'a'], class_=re.compile('title|heading', re.I))
                                title = title_elem.get_text(strip=True) if title_elem else None
                                
                                if not title:
                                    continue
                                
                                link_elem = item.find('a', href=True)
                                event_url = link_elem.get('href', '') if link_elem else None
                                if event_url and not event_url.startswith('http'):
                                    event_url = 'https://www.timeout.com' + event_url
                                
                                date_elem = item.find(['time', 'span'], class_=re.compile('date', re.I))
                                date = date_elem.get_text(strip=True) if date_elem else "TBA"
                                
                                desc_elem = item.find(['p', 'div'], class_=re.compile('summary|description', re.I))
                                description = desc_elem.get_text(strip=True)[:250] if desc_elem else ""
                                
                                img_elem = item.find('img', src=True)
                                image_url = img_elem.get('src', '') or img_elem.get('data-src', '') if img_elem else ""
                                
                                events.append({
                                    'title': title,
                                    'description': description,
                                    'date': date,
                                    'time': '',
                                    'venue': 'Sydney, Australia',
                                    'image_url': image_url,
                                    'event_url': event_url,
                                    'source': 'Time Out Sydney'
                                })
                            except Exception:
                                continue
                        
                        if events:
                            break
                except Exception:
                    continue
        except Exception as e:
            print(f"Error scraping Time Out: {e}")
        
        return events
    
    def scrape_facebook_events(self):
        """Scrape events from Facebook Events for Sydney"""
        events = []
        if not REQUESTS_AVAILABLE:
            return events
        try:
            url = "https://www.facebook.com/events/search/?q=Sydney%20Australia"
            response = requests.get(url, headers=self.headers, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                event_links = soup.find_all('a', href=re.compile('/events/'))
                
                seen_urls = set()
                for link in event_links[:20]:
                    try:
                        title = link.get_text(strip=True)
                        event_url = link.get('href', '')
                        if event_url and not event_url.startswith('http'):
                            event_url = 'https://www.facebook.com' + event_url
                        
                        if title and event_url and len(title) > 5 and event_url not in seen_urls:
                            seen_urls.add(event_url)
                            events.append({
                                'title': title,
                                'description': f"Facebook event in Sydney",
                                'date': 'TBA',
                                'time': '',
                                'venue': 'Sydney, Australia',
                                'image_url': '',
                                'event_url': event_url,
                                'source': 'Facebook'
                            })
                    except Exception:
                        continue
        except Exception as e:
            print(f"Error scraping Facebook: {e}")
        
        return events
    
    def scrape_all(self):
        """Scrape events from all sources"""
        all_events = []
        
        print("Scraping Eventbrite...")
        all_events.extend(self.scrape_eventbrite())
        time.sleep(2)
        
        print("Scraping Humanitix...")
        all_events.extend(self.scrape_humanitix())
        time.sleep(2)
        
        print("Scraping Eventfinda...")
        all_events.extend(self.scrape_eventfinda())
        time.sleep(2)
        
        print("Scraping Time Out Sydney...")
        all_events.extend(self.scrape_timeout_sydney())
        time.sleep(2)
        
        print("Scraping Facebook Events...")
        all_events.extend(self.scrape_facebook_events())
        
        # Save to database
        return self.save_events(all_events)
    
    def save_events(self, events):
        """Save events to database, avoiding duplicates"""
        conn = sqlite3.connect(self.db_name)
        c = conn.cursor()
        
        new_count = 0
        for event in events:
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
                new_count += 1
            except Exception as e:
                continue
        
        conn.commit()
        conn.close()
        
        print(f"Saved {new_count} new events")
        return new_count
