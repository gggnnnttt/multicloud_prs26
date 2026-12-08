from pathlib import Path

from dotenv import load_dotenv

from amazon import Amazon
from azure_blob import Azure
from google_cloud import Google
from gui import App


def main():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    App([Amazon, Azure, Google]).run()


if __name__ == "__main__":
    main()
