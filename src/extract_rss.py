
import feedparser
import json

from pathlib import Path


def main():
    print("Starting NPR news extraction...")

    # Define RSS feed URL
    rss_url = "https://feeds.npr.org/1001/rss.xml"

    # Read RSS feed
    feed = feedparser.parse(rss_url)

    print("Feed title:", feed.feed.get("title", "Unknown"))
    print("Total articles found:", len(feed.entries))

    # Find project root directory
    project_root = Path(__file__).resolve().parents[1]

    # Create raw data folder
    raw_folder = project_root / "data" / "raw"
    raw_folder.mkdir(parents=True, exist_ok=True)

    # Save original parsed RSS entries
    raw_file = raw_folder / "raw_rss.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(
            [dict(entry) for entry in feed.entries],
            file,
            ensure_ascii=False,
            indent=4
        )

    # Standardize NPR articles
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

    # Validate required fields
    required_fields = [
        "article_id",
        "title",
        "source_name",
        "topic",
        "url",
        "published_at"
    ]

    valid_articles = []
    invalid_articles = []

    for article in rss_articles:
        is_valid = True

        for field in required_fields:
            if not article.get(field):
                is_valid = False
                print(
                    f"Missing field '{field}' "
                    f"in article: {article.get('article_id')}"
                )

        if is_valid:
            valid_articles.append(article)
        else:
            invalid_articles.append(article)

    # Create processed data folder
    processed_folder = project_root / "data" / "processed"
    processed_folder.mkdir(parents=True, exist_ok=True)

    # Save validated NPR articles
    processed_file = processed_folder / "clean_rss.json"

    with open(processed_file, "w", encoding="utf-8") as file:
        json.dump(
            valid_articles,
            file,
            ensure_ascii=False,
            indent=4
        )

    # Print extraction and validation results
    print("\nExtraction results:")
    print("Total raw articles:", len(feed.entries))
    print("Valid articles:", len(valid_articles))
    print("Invalid articles:", len(invalid_articles))
    print("Raw data saved to:", raw_file)
    print("Clean data saved to:", processed_file)

    if valid_articles:
        print("\nFirst clean article:")
        print(valid_articles[0])
    else:
        print("No valid NPR articles found.")


if __name__ == "__main__":
    main()
