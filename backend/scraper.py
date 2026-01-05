import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime
from app import db, Product

def clean_price(price_str):
    """
    Extracts numerical price from string, handling '₦', commas, etc.
    """
    if not price_str:
        return 0.0
    # Remove currency symbols, commas, and whitespace
    clean_str = re.sub(r'[^\d.]', '', price_str)
    try:
        return float(clean_str)
    except ValueError:
        return 0.0

def scrape_jumia(search_term):
    """
    Scrapes Jumia Nigeria for products matching the search_term.
    """
    url = f"https://www.jumia.com.ng/catalog/?q={search_term.replace(' ', '+')}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    products = []
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print(f"Failed to fetch Jumia: {response.status_code}")
            return []

        soup = BeautifulSoup(response.content, 'html.parser')
        # Jumia structure (may change, based on common patterns)
        # Look for 'article' tags with class 'prd' or similar
        items = soup.find_all('article', class_='prd')
        
        for item in items[:5]: # increased limit slightly but keep it reasonable
            try:
                name_tag = item.find('h3', class_='name')
                price_tag = item.find('div', class_='prc')
                link_tag = item.find('a', class_='core')
                
                if name_tag and price_tag and link_tag:
                    name = name_tag.text.strip()
                    price = clean_price(price_tag.text)
                    relative_link = link_tag.get('href')
                    link = f"https://www.jumia.com.ng{relative_link}" if relative_link.startswith('/') else relative_link
                    
                    products.append({
                        'brand': 'Unknown/Generic', # generic default
                        'specs': name, # using name as specs for now
                        'price': price,
                        'vendor_url': link,
                        'type': 'panel' if 'panel' in search_term.lower() else 'battery'
                    })
            except Exception as e:
                print(f"Error parsing Jumia item: {e}")
                continue
                
    except Exception as e:
        print(f"Jumia scrape error: {e}")
        
    return products

def scrape_konga(search_term):
    """
    Scrapes Konga for products matching the search_term.
    """
    # Konga uses an API often, or dynamic rendering. Simple requests might fail if it's SPA.
    # We will try a basic search URL.
    url = f"https://www.konga.com/search?search={search_term.replace(' ', '%20')}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    products = []
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
             print(f"Failed to fetch Konga: {response.status_code}")
             return []
             
        soup = BeautifulSoup(response.content, 'html.parser')
        # This is a guess as Konga is React-based usually and classes are hashed.
        # Fallback to searching for specific structure might be hard without Selenium.
        # Trying a generic approach for Konga if requests returns HTML.
        # If Konga is purely JS-rendered, this requests approach will return mostly empty skeleton.
        # For the purpose of this task I will attempt to find product cards if they exist in semantic HTML.
        
        # NOTE: Real Konga scraping likely requires Selenium/Playwright or API reverse engineering.
        # I will implement a placeholder log if no items found.
        
        # Attempt to find list items
        items = soup.find_all('li', class_=re.compile(r'bbi-')) # Hypothetical class prefix
        
        if not items:
             # Fallback: check if we can find any products key in json script?
             # For now, let's just return empty list to avoid breaking app if structure is opaque.
             pass

    except Exception as e:
        print(f"Konga scrape error: {e}")
        
    return products

def scrape_others(search_term):
    # Placeholder for other sites: itelsolar, novelsolar
    # These might be simpler HTML sites.
    return []

def update_market_prices(app):
    """
    Main function to orchestrate scraping and DB update.
    Needs 'app' to create application context if not already active, 
    though usually called within a route which has context.
    """
    search_terms = ['Jinko Solar Panel', 'Felicity Lithium Battery']
    
    all_products = []
    
    for term in search_terms:
        print(f"Scraping for {term}...")
        jumia_results = scrape_jumia(term)
        all_products.extend(jumia_results)
        
        # Konga currently might not work with pure requests, skipping for now to avoid noise
        # konga_results = scrape_konga(term) 
        # all_products.extend(konga_results)
        
    # Update Database
    with app.app_context():
        count = 0
        for p_data in all_products:
            # Check if exists by URL to avoid dupes? Or just add new? 
            # Let's assume URL is unique enough for now.
            existing = Product.query.filter_by(vendor_url=p_data['vendor_url']).first()
            
            if existing:
                existing.price = p_data['price']
                existing.last_updated = datetime.utcnow()
            else:
                new_product = Product(
                    brand=p_data['brand'],
                    type=p_data['type'],
                    specs=p_data['specs'],
                    price=p_data['price'],
                    vendor_url=p_data['vendor_url']
                )
                db.session.add(new_product)
            count += 1
        
        try:
            db.session.commit()
            return f"Updated/Added {count} products successfully."
        except Exception as e:
            db.session.rollback()
            return f"Database error: {e}"
