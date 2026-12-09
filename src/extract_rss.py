import feedparser
import json

from pathlib import Path



def main():

    print("Starting RSS extraction...")

    # Define RSS feed URL
    rss_url = "https://feeds.npr.org/1001/rss.xml"

    # Read RSS feed
    feed = feedparser.parse(rss_url)

    print("Feed title:", feed.feed.title)
    print("Total articles found:", len(feed.entries))

    for entry in feed.entries:
        print("Title:", entry.title)
        print("Link:", entry.link)
        print("Published:", entry.published)
        print("Summary:", entry.summary)
        print("-" * 40)

    # Extract articles
    rss_articles = []
    for entry in feed.entries:
        article = {
            "article_id": entry.get("id"),
            "title": entry.get("title"),
            "source_name": "NPR",
            "topic": "General", 
            "url": entry.get("link"),
            "published_at": entry.get("published")
        }

        rss_articles.append(article)

    # Validate rss articles
    required_fields = [
        "article_id", 
        "title", 
        "source_name", 
        "topic",
        "url",
        "published_at"]

    valid_articles = []
    invalid_articles = []

    for article in rss_articles:
        is_valid = True
        for field in required_fields:
            if not article.get(field):
                is_valid = False
                print(f"Missing field '{field}' in article: {article.get('article_id')}")
        if is_valid:
            valid_articles.append(article)
        else:
            invalid_articles.append(article)

    print(f"Total NPR articles: {len(rss_articles)}")
    print(f"Valid articles: {len(valid_articles)}")
    print(f"Invalid articles: {len(invalid_articles)}")

    # Create raw folder
    project_root = Path(__file__).resolve().parents[1]

    raw_folder = project_root / "data" / "raw"
    raw_folder.mkdir(parents=True, exist_ok=True)

    # Save raw RSS articles
    raw_file = raw_folder / "raw_rss.json"

    # Save raw RSS entries
    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(
            [dict(entry) for entry in feed.entries],
            file,
            ensure_ascii=False,
            indent=4
        )

    # Create processed folder
    processed_folder = project_root / "data" / "processed"
    processed_folder.mkdir(parents=True, exist_ok=True)

    # Save processed RSS articles
    processed_file = processed_folder / "clean_rss.json"

    with open(processed_file, "w", encoding="utf-8") as file:
        json.dump(valid_articles, file, ensure_ascii=False, indent=4)


    # Save articles
    print("Saved raw RSS articles to:", raw_file)
    print("Saved clean RSS articles to:", processed_file)


if __name__ == "__main__":
    main()