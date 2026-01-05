import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '.'))

from scraper import clean_price, scrape_jumia

def test_clean_price():
    print("Testing clean_price...")
    params = [
        ("₦ 50,000", 50000.0),
        ("200,500.00", 200500.0),
        ("N1,200", 1200.0),
        ("", 0.0),
        ("Free", 0.0)
    ]
    for input_str, expected in params:
        result = clean_price(input_str)
        status = "PASS" if result == expected else f"FAIL (Got {result})"
        print(f"  '{input_str}' -> {expected}: {status}")

def test_scrape_jumia():
    print("\nTesting scrape_jumia (Live)...")
    # Use a specific term to avoid getting 0 results if possible, but 'solar panel' should work
    term = "Solar Panel" 
    results = scrape_jumia(term)
    print(f"Found {len(results)} items.")
    for r in results[:3]:
        print(f"  - {r['specs']} | {r['price']} | {r['vendor_url']}")

if __name__ == "__main__":
    test_clean_price()
    try:
        test_scrape_jumia()
    except Exception as e:
        print(f"Scrape failed: {e}")
