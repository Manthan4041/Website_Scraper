let currentEventUrl = '';

// Load events on page load
document.addEventListener('DOMContentLoaded', () => {
    loadEvents();
    
    // Initialize event listeners after DOM is ready
    initializeEventListeners();
    
    // Reset button state on page visibility change (user returns via back button)
    document.addEventListener('visibilitychange', () => {
        if (!document.hidden) {
            // Page became visible again, reset any stuck button states
            resetButtonStates();
        }
    });
    
    // Also reset on page focus
    window.addEventListener('focus', resetButtonStates);
    
    // Reset button states on initial load in case user came back
    resetButtonStates();
});

function resetButtonStates() {
    const submitBtn = document.querySelector('#emailForm .btn-primary');
    if (submitBtn) {
        // If button is disabled or showing redirecting state, reset it
        if (submitBtn.disabled || submitBtn.textContent.includes('Redirecting') || submitBtn.textContent.includes('Processing')) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Continue to Event';
        }
    }
}

function initializeEventListeners() {
    // Close modal with X button
    const closeBtn = document.querySelector('.close');
    if (closeBtn) {
        closeBtn.addEventListener('click', closeEmailModal);
    } else {
        console.error('Close button not found');
    }
    
    // Handle form submission
    const emailForm = document.getElementById('emailForm');
    if (emailForm) {
        emailForm.addEventListener('submit', handleEmailFormSubmit);
    } else {
        console.error('Email form not found');
    }
}

async function handleEmailFormSubmit(e) {
    e.preventDefault();
    
    const email = document.getElementById('email').value;
    const optIn = document.getElementById('optIn').checked;
    
    if (!email) {
        alert('Please enter your email address');
        return;
    }
    
    const submitBtn = e.target.querySelector('.btn-primary');
    if (!submitBtn) {
        alert('Form submission error. Please refresh the page.');
        return;
    }
    
    const originalText = submitBtn.textContent;
    submitBtn.textContent = 'Processing...';
    submitBtn.disabled = true;
    
    try {
        const response = await fetch('/api/email', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                email: email,
                event_url: currentEventUrl,
                opt_in: optIn
            })
        });
        
        const data = await response.json();
        
        if (response.ok && data.redirect_url) {
            submitBtn.textContent = 'Redirecting...';
            
            // Redirect after short delay
            const redirectTimeout = setTimeout(() => {
                try {
                    // Close modal first
                    closeEmailModal();
                    // Use window.location.href for external redirects (allows back button)
                    window.location.href = data.redirect_url;
                } catch (err) {
                    console.error('Redirect error:', err);
                    // If redirect fails, reset button
                    submitBtn.textContent = originalText;
                    submitBtn.disabled = false;
                }
            }, 500);
            
            // Safety timeout: if user hasn't navigated away after 3 seconds, reset button
            const resetTimeout = setTimeout(() => {
                // Check if we're still on the same page (navigation didn't happen)
                if (submitBtn && submitBtn.textContent === 'Redirecting...') {
                    submitBtn.textContent = originalText;
                    submitBtn.disabled = false;
                }
            }, 3000);
            
            // Clear reset timeout if redirect happens
            setTimeout(() => {
                clearTimeout(resetTimeout);
            }, 1000);
            
        } else {
            submitBtn.textContent = originalText;
            submitBtn.disabled = false;
            alert(data.error || 'An error occurred. Please try again.');
        }
    } catch (error) {
        console.error('Error submitting email:', error);
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;
        alert('An error occurred. Please try again.');
    }
}

async function loadEvents() {
    try {
        const response = await fetch('/api/events');
        const events = await response.json();
        
        const loading = document.getElementById('loading');
        const container = document.getElementById('events-container');
        const noEvents = document.getElementById('no-events');
        const statsBar = document.getElementById('stats-bar');
        
        loading.style.display = 'none';
        
        if (events.length === 0) {
            noEvents.style.display = 'block';
            return;
        }
        
        // Update stats
        updateStats(events);
        statsBar.style.display = 'flex';
        
        container.innerHTML = '';
        events.forEach((event, index) => {
            const card = createEventCard(event);
            card.style.animationDelay = `${index * 0.1}s`;
            container.appendChild(card);
        });
    } catch (error) {
        console.error('Error loading events:', error);
        document.getElementById('loading').innerHTML = '<p>Error loading events. Please refresh the page.</p>';
    }
}

function updateStats(events) {
    const totalEvents = events.length;
    const sources = new Set(events.map(e => e.source)).size;
    
    // Count events this week
    const now = new Date();
    const weekFromNow = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000);
    const thisWeek = events.filter(event => {
        if (!event.date || event.date === 'TBA') return false;
        try {
            const eventDate = new Date(event.date);
            return eventDate >= now && eventDate <= weekFromNow;
        } catch {
            return false;
        }
    }).length;
    
    document.getElementById('total-events').textContent = totalEvents;
    document.getElementById('this-week').textContent = thisWeek;
    document.getElementById('sources').textContent = sources;
}

function createEventCard(event) {
    const card = document.createElement('div');
    card.className = 'event-card';
    
    const imageContainer = document.createElement('div');
    imageContainer.className = 'event-image-container';
    
    if (event.image_url) {
        const img = document.createElement('img');
        img.src = event.image_url;
        img.alt = event.title;
        img.className = 'event-image';
        img.onerror = function() {
            this.style.display = 'none';
            const placeholder = document.createElement('div');
            placeholder.className = 'event-image-placeholder';
            placeholder.textContent = '🎉';
            imageContainer.appendChild(placeholder);
        };
        imageContainer.appendChild(img);
    } else {
        const placeholder = document.createElement('div');
        placeholder.className = 'event-image-placeholder';
        placeholder.textContent = '🎉';
        imageContainer.appendChild(placeholder);
    }
    
    const badge = document.createElement('div');
    badge.className = 'event-badge';
    badge.textContent = event.source || 'Event';
    imageContainer.appendChild(badge);
    
    const content = document.createElement('div');
    content.className = 'event-content';
    
    const title = document.createElement('h3');
    title.className = 'event-title';
    title.textContent = event.title;
    content.appendChild(title);
    
    if (event.description) {
        const desc = document.createElement('p');
        desc.className = 'event-description';
        desc.textContent = event.description;
        content.appendChild(desc);
    }
    
    const details = document.createElement('div');
    details.className = 'event-details';
    
    if (event.date) {
        const dateDetail = document.createElement('div');
        dateDetail.className = 'event-detail';
        dateDetail.innerHTML = `
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
                <path d="M19 4h-1V2h-2v2H8V2H6v2H5c-1.11 0-1.99.9-1.99 2L3 20c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 16H5V9h14v11zM5 7V6h14v1H5z"/>
            </svg>
            <span>${escapeHtml(event.date)} ${event.time ? escapeHtml(event.time) : ''}</span>
        `;
        details.appendChild(dateDetail);
    }
    
    if (event.venue) {
        const venueDetail = document.createElement('div');
        venueDetail.className = 'event-detail';
        venueDetail.innerHTML = `
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
                <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
            </svg>
            <span>${escapeHtml(event.venue)}</span>
        `;
        details.appendChild(venueDetail);
    }
    
    content.appendChild(details);
    
    const btn = document.createElement('button');
    btn.className = 'btn-tickets';
    btn.textContent = 'GET TICKETS';
    btn.onclick = () => openEmailModal(event.event_url);
    content.appendChild(btn);
    
    card.appendChild(imageContainer);
    card.appendChild(content);
    
    return card;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function openEmailModal(eventUrl) {
    currentEventUrl = eventUrl;
    const modal = document.getElementById('emailModal');
    modal.style.display = 'block';
    
    // Reset form
    const form = document.getElementById('emailForm');
    form.reset();
    document.getElementById('optIn').checked = true;
    
    // Reset button state in case it was stuck in redirecting state
    const submitBtn = form.querySelector('.btn-primary');
    if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Continue to Event';
    }
}

function closeEmailModal() {
    const modal = document.getElementById('emailModal');
    modal.style.display = 'none';
    currentEventUrl = '';
    
    // Reset button state when closing modal
    resetButtonStates();
}

// Close modal when clicking outside
window.addEventListener('click', function(event) {
    const modal = document.getElementById('emailModal');
    if (event.target === modal) {
        closeEmailModal();
    }
});
