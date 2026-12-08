import asyncio
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from browser_use import Tools

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

tools = Tools()

# 🔍 Read the hidden rating word from a book's page
def _fetch_rating(url):
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    tag = soup.select_one("div.product_main p.star-rating")
    if not tag:
        return None
    for c in tag["class"]:
        if c in RATING_WORDS:
            return RATING_WORDS[c]
    return None

# 🔧 The special tool the robot can use
@tools.action(description=(
    "Read the exact star rating (1 to 5) of a book on books.toscrape.com. "
    "First open the book's own page, then pass that page's full URL. "
    "Use this instead of counting star images."
))
async def read_star_rating(book_page_url: str) -> str:
    # 🚧 Safety: only allow this one website
    if urlparse(book_page_url).netloc != "books.toscrape.com":
        return "Error: only books.toscrape.com book pages are allowed."
    try:
        rating = await asyncio.to_thread(_fetch_rating, book_page_url)
    except Exception as e:
        return f"Error reading page: {e}"
    if rating is None:
        return "Error: no rating found. Make sure this is a single book's page, not a category page."
    return f"The book's star rating is {rating} out of 5."