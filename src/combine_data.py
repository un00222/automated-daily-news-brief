
import json
from pathlib import Path


def main():
    print("Starting data combination...")

    # Find the project root directory
    project_root = Path(__file__).resolve().parents[1]

    # Define input file paths
    guardian_file = project_root / "data" / "processed" / "clean_api.json"
    npr_file = project_root / "data" / "processed" / "clean_rss.json"

    # Load Guardian articles
    with open(guardian_file, "r", encoding="utf-8") as file:
        guardian_data = json.load(file)

    # Load NPR articles
    with open(npr_file, "r", encoding="utf-8") as file:
        npr_data = json.load(file)

    # Combine articles from both sources
    combined_data = guardian_data + npr_data

    # Initialize deduplication variables
    unique_urls = set()
    deduplicated_data = []
    missing_url_count = 0
    duplicate_count = 0

    # Remove articles with missing or duplicate URLs
    for article in combined_data:
        article_url = article.get("url")

        if not article_url:
            missing_url_count += 1

        elif article_url in unique_urls:
            duplicate_count += 1

        else:
            unique_urls.add(article_url)
            deduplicated_data.append(article)

    # Print data quality results
    print("\nData quality results:")
    print("Guardian articles:", len(guardian_data))
    print("NPR articles:", len(npr_data))
    print("Total articles before deduplication:", len(combined_data))
    print("Articles with missing URLs:", missing_url_count)
    print("Duplicate articles removed:", duplicate_count)
    print("Total unique articles:", len(deduplicated_data))

    # Create the combined data folder
    combined_folder = project_root / "data" / "combined"
    combined_folder.mkdir(parents=True, exist_ok=True)

    # Define output file path
    combined_file = combined_folder / "combined_data.json"

    # Save deduplicated articles
    with open(combined_file, "w", encoding="utf-8") as file:
        json.dump(
            deduplicated_data,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nCombined data saved to:", combined_file)


if __name__ == "__main__":
    main()
