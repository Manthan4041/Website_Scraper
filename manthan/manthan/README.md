# Sydney Events Website

A beautiful web application that automatically scrapes and displays events happening in Sydney, Australia. The website features automatic updates, email collection with opt-in, and seamless redirection to original event pages.

## Features

- 🎯 **Automatic Event Scraping**: Scrapes events from multiple sources (Eventbrite, Facebook Events, Time Out Sydney)
- 🎨 **Beautiful UI**: Modern, responsive design with smooth animations
- 📧 **Email Collection**: Collects user emails with opt-in checkbox before redirecting to event pages
- 🔄 **Auto-Updates**: Automatically refreshes events every 6 hours
- 💾 **Database Storage**: SQLite database for storing events and email submissions
- 📱 **Responsive Design**: Works perfectly on desktop, tablet, and mobile devices

## Technology Stack

- **Backend**: Flask (Python)
- **Scraping**: BeautifulSoup4, Requests
- **Database**: SQLite
- **Scheduler**: APScheduler for automatic updates
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or navigate to the project directory**
   ```bash
   cd manthan
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Open your browser**
   Navigate to `http://localhost:5000`

## How It Works

### Event Scraping

The application scrapes events from multiple sources:
- **Eventbrite**: Popular event platform with Sydney events
- **Facebook Events**: Social media events
- **Time Out Sydney**: Local event listings

The scraper runs:
- Once on application startup
- Automatically every 6 hours via APScheduler
- Manually via the `/api/scrape` endpoint (POST request)

### Email Collection Flow

1. User clicks "GET TICKETS" button on any event
2. Modal popup appears requesting email address
3. User enters email and optionally checks opt-in box
4. Email is saved to database
5. User is redirected to the original event website

### Database Schema

**Events Table:**
- id, title, description, date, time, venue
- image_url, event_url (unique), source
- created_at, updated_at

**Emails Table:**
- id, email, event_id, event_url
- opt_in (boolean), created_at

## API Endpoints

- `GET /` - Main page
- `GET /api/events` - Get all events (JSON)
- `POST /api/email` - Submit email and get redirect URL
- `POST /api/scrape` - Manually trigger event scraping

## Configuration

### Update Frequency

To change how often events are scraped, edit `scheduler.py`:
```python
scheduler.add_job(
    func=scrape_job,
    trigger="interval",
    hours=6,  # Change this value
    ...
)
```

### Scraping Sources

Add or modify scraping sources in `scraper.py`:
- Add new methods like `scrape_custom_source()`
- Call them in `scrape_all()`

## Troubleshooting

### No Events Showing

1. Check if scraper is running: Look for console output
2. Verify database exists: Check for `events.db` file
3. Manually trigger scrape: `POST /api/scrape`
4. Check network connectivity for scraping

### Scraping Issues

Some websites may block automated requests. If scraping fails:
- The application will continue running
- Check console for error messages
- Consider adding delays between requests
- Some sites may require Selenium for JavaScript-rendered content

## Project Structure

```
manthan/
├── app.py                 # Flask application
├── scraper.py             # Web scraping logic
├── scheduler.py           # Automatic update scheduler
├── requirements.txt       # Python dependencies
├── events.db             # SQLite database (created on first run)
├── templates/
│   └── index.html        # Main HTML template
└── static/
    ├── css/
    │   └── style.css     # Stylesheet
    └── js/
        └── app.js        # Frontend JavaScript
```

## Notes

- The scraper uses respectful delays between requests
- Events are deduplicated by URL
- Email addresses are stored securely in the database
- The application respects website robots.txt (consider adding robots.txt checking)

## Future Enhancements

- Add more event sources
- Implement email notifications for new events
- Add event categories and filtering
- Search functionality
- User accounts and favorites
- Integration with calendar apps

## License

This project uses open-source tools and is intended for educational purposes. Please respect the terms of service of websites you scrape.

## Support

For issues or questions, please check the console output for error messages and ensure all dependencies are installed correctly.
