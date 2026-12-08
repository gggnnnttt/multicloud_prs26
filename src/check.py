import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv


def commands(key):
    aws = f"s3://{os.environ.get('AWS_BUCKET', 'chunk-store-aws')}/"
    gcs = f"gs://{os.environ.get('GCS_BUCKET', 'persrepl-gentian-chunks')}/"
    container = os.environ.get("AZURE_CONTAINER", "chunks")
    if key is None:
        return [
            ["aws", "s3", "ls", "--recursive", aws],
            ["gcloud", "storage", "ls", "-l", gcs + "**"],
            ["az", "storage", "blob", "list", "--container-name", container, "--output", "table"],
        ]
    return [
        ["aws", "s3", "cp", aws + key, "-"],
        ["gcloud", "storage", "cat", gcs + key],
        ["az", "storage", "blob", "download", "--container-name", container, "--name", key,
         "--no-progress", "--output", "none"],
    ]


def main():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    key = sys.argv[1] if len(sys.argv) > 1 else None
    for command in commands(key):
        print(f"\nafter running {shlex.join(command)}:\n", flush=True)
        if shutil.which(command[0]) is None:
            print(f"{command[0]} is not installed")
            continue
        subprocess.run(command)


if __name__ == "__main__":
    main()
