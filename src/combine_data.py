import json

from pathlib import Path

def main():

    print("Starting data combination...")

    # Find the project root directory
    project_root = Path(__file__).resolve().parents[1]

    # Load the processed data from both sources
    gaurdian_file = project_root / "data" / "processed" / "clean_api.json"
    npr_file = project_root / "data" / "processed" / "clean_rss.json"

    # Read the processed data
    with open(gaurdian_file, "r", encoding="utf-8") as file:
        gaurdian_data = json.load(file)

    with open(npr_file, "r", encoding="utf-8") as file:
        npr_data = json.load(file)

    # Combine the data
    combined_data = gaurdian_data + npr_data

    # create combined folder
    combined_folder = project_root / "data" / "combined"
    combined_folder.mkdir(parents=True, exist_ok=True)  

    # Save the combined data
    combined_file = combined_folder / "combined_data.json"
    with open(combined_file, "w", encoding="utf-8") as file:
        json.dump(combined_data, file, ensure_ascii=False, indent=4)

    print("Guardian articles:", len(gaurdian_data))
    print("NPR articles:", len(npr_data))
    print("Total combined articles:", len(combined_data))
    print("Combined data saved to:", combined_file)

if __name__ == "__main__":
    main()