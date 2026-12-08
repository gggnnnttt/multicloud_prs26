import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

PREFIX = "uploads/"


def commands(filename):
    aws = f"s3://{os.environ.get('AWS_BUCKET', 'chunk-store-aws')}/{PREFIX}"
    gcs = f"gs://{os.environ.get('GCS_BUCKET', 'persrepl-gentian-chunks')}/{PREFIX}"
    container = os.environ.get("AZURE_CONTAINER", "chunks")
    if filename is None:
        return [
            ["aws", "s3", "ls", aws],
            ["gcloud", "storage", "ls", "-l", gcs],
            ["az", "storage", "blob", "list", "--container-name", container, "--prefix", PREFIX, "--output", "table"],
        ]
    return [
        ["aws", "s3", "cp", aws + filename, "-"],
        ["gcloud", "storage", "cat", gcs + filename],
        ["az", "storage", "blob", "download", "--container-name", container, "--name", PREFIX + filename,
         "--no-progress", "--output", "none"],
    ]


def main():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    filename = sys.argv[1] if len(sys.argv) > 1 else None
    for command in commands(filename):
        print(f"\nafter running {shlex.join(command)}:\n", flush=True)
        if shutil.which(command[0]) is None:
            print(f"{command[0]} is not installed")
            continue
        subprocess.run(command)


if __name__ == "__main__":
    main()
