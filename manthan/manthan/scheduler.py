import atexit

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from scraper import EventScraper
    APSCHEDULER_AVAILABLE = True
    scheduler = BackgroundScheduler()
except Exception as e:
    APSCHEDULER_AVAILABLE = False
    print(f"Warning: APScheduler not available: {e}")

def scrape_job():
    """Job to run event scraping"""
    if not APSCHEDULER_AVAILABLE:
        return
    print("Running scheduled scrape...")
    try:
        from scraper import EventScraper
        scraper = EventScraper()
        scraper.scrape_all()
        print("Scheduled scrape completed")
    except Exception as e:
        print(f"Scheduled scrape failed: {e}")

def setup_scheduler():
    """Setup the scheduler to run scraping every 6 hours"""
    if not APSCHEDULER_AVAILABLE:
        print("Scheduler not available, skipping automatic updates")
        return
    try:
        scheduler.add_job(
            func=scrape_job,
            trigger="interval",
            hours=6,
            id='scrape_events',
            name='Scrape Sydney Events',
            replace_existing=True
        )
        scheduler.start()
        
        # Shut down the scheduler when exiting the app
        atexit.register(lambda: scheduler.shutdown())
    except Exception as e:
        print(f"Failed to setup scheduler: {e}")
