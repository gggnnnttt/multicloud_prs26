import os

from google.cloud import storage


class Google:
    name = "Google Cloud Storage"

    def __init__(self):
        self.bucket = os.environ.get("GCS_BUCKET", "persrepl-gentian-chunks")
        self.client = storage.Client()
        self.blobs = self.client.bucket(self.bucket)

    def put(self, key, data):
        self.blobs.blob(key).upload_from_string(data)

    def get(self, key):
        return self.blobs.blob(key).download_as_bytes()

    def keys(self, prefix):
        return [blob.name for blob in self.client.list_blobs(self.bucket, prefix=prefix)]
