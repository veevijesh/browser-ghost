import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://books.toscrape.com/"
CATEGORIES = ["Travel", "Poetry", "Music", "Mystery", "Philosophy"]
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
SITE = "On books.toscrape.com"

# 📥 Download a page and get it ready to read
def get_soup(url):
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    resp.encoding = "utf-8"
    time.sleep(0.3)  # be polite to the website
    return BeautifulSoup(resp.text, "html.parser")

# 🗂️ Find the link for every category in the sidebar
def get_category_links():
    soup = get_soup(BASE)
    return {
        a.get_text(strip=True): urljoin(BASE, a["href"])
        for a in soup.select("div.side_categories ul li ul li a")
    }

# 📚 Read every book in a category, following "next" pages
def scrape_category(url):
    books = []
    while url:
        soup = get_soup(url)
        for card in soup.select("article.product_pod"):
            price_text = card.select_one("p.price_color").get_text()
            rating_classes = card.select_one("p.star-rating")["class"]
            books.append({
                "title": card.select_one("h3 a")["title"],
                "price": float(re.sub(r"[^\d.]", "", price_text)),
                "rating": next(RATING_WORDS[c] for c in rating_classes if c in RATING_WORDS),
            })
        next_link = soup.select_one("li.next a")
        url = urljoin(url, next_link["href"]) if next_link else None
    return books

# ✂️ "The Road to Little Dribbling: Adventures..." → "the road to little dribbling"
def short_title(title):
    short = re.split(r"[:(]", title)[0].strip().lower()
    return short or title.lower()

# 📝 Turn one category's books into exam questions
def make_tasks(name, books):
    slug = name.lower().replace(" ", "_")
    tasks = []

    tasks.append({
        "id": f"{slug}_cheapest_price", "skill": "compare", "type": "number",
        "task": f"{SITE}, what is the price of the cheapest book in the {name} category?",
        "expected": min(b["price"] for b in books),
    })

    tasks.append({
        "id": f"{slug}_book_count", "skill": "count", "type": "number",
        "task": f"{SITE}, how many books are in the {name} category?",
        "expected": len(books),
    })

    top_price = max(b["price"] for b in books)
    top_books = [b for b in books if b["price"] == top_price]
    if len(top_books) == 1:  # skip if there's a tie, so the answer is never ambiguous
        tasks.append({
            "id": f"{slug}_most_expensive_title", "skill": "compare", "type": "text",
            "task": f"{SITE}, what is the title of the most expensive book in the {name} category?",
            "expected": short_title(top_books[0]["title"]),
        })

    first = books[0]
    tasks.append({
        "id": f"{slug}_first_book_rating", "skill": "visual", "type": "number",
        "task": f"{SITE}, what is the star rating (1 to 5) of the book '{first['title']}'?",
        "expected": first["rating"],
    })
    return tasks

def main():
    links = get_category_links()
    all_tasks = []
    for name in CATEGORIES:
        if name not in links:
            print(f"⚠️ Category '{name}' not found, skipping")
            continue
        books = scrape_category(links[name])
        print(f"📚 {name}: {len(books)} books")
        all_tasks.extend(make_tasks(name, books))

    Path("tasks.json").write_text(json.dumps(all_tasks, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n✅ Wrote {len(all_tasks)} questions to tasks.json")

if __name__ == "__main__":
    main()