
import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv


def main():
    print("Starting Guardian news extraction...")

    # Find the project root directory
    project_root = Path(__file__).resolve().parents[1]

    # Load API key from environment file
    load_dotenv(project_root / ".env")

    api_key = os.getenv("GUARDIAN_API_KEY")

    if not api_key:
        raise ValueError(
            "API key not found. Please set GUARDIAN_API_KEY in your .env file."
        )

    # Define API endpoint
    url = "https://content.guardianapis.com/search"

    # Define request parameters
    params = {
        "api-key": api_key,
        "order-by": "newest",
        "page-size": 100
    }

    # Request news and check response status
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    # Convert API response into Python data
    news_data = response.json()
    articles = news_data["response"]["results"]

    # Create raw data folder
    raw_folder = project_root / "data" / "raw"
    raw_folder.mkdir(parents=True, exist_ok=True)

    # Save original API response
    raw_file = raw_folder / "raw_api.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(news_data, file, ensure_ascii=False, indent=4)

    # Standardize Guardian articles
    clean_articles = []

    for article in articles:
        clean_article = {
            "article_id": article.get("id"),
            "title": article.get("webTitle"),
            "source_name": "The Guardian",
            "topic": article.get("sectionName"),
            "url": article.get("webUrl"),
            "published_at": article.get("webPublicationDate")
        }

        clean_articles.append(clean_article)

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

    for article in clean_articles:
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

    # Save validated articles
    processed_file = processed_folder / "clean_api.json"

    with open(processed_file, "w", encoding="utf-8") as file:
        json.dump(valid_articles, file, ensure_ascii=False, indent=4)

    # Print extraction and validation results
    print("\nExtraction results:")
    print("Total raw articles:", len(articles))
    print("Valid articles:", len(valid_articles))
    print("Invalid articles:", len(invalid_articles))
    print("Raw data saved to:", raw_file)
    print("Clean data saved to:", processed_file)

    if valid_articles:
        print("\nFirst clean article:")
        print(valid_articles[0])
    else:
        print("No valid articles found.")


if __name__ == "__main__":
    main()
