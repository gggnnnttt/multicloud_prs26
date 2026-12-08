import os

from azure.storage.blob import BlobServiceClient


class Azure:
    name = "Azure Blob"

    def __init__(self):
        service = BlobServiceClient.from_connection_string(os.environ["AZURE_STORAGE_CONNECTION_STRING"])
        self.bucket = os.environ.get("AZURE_CONTAINER", "chunks")
        self.container = service.get_container_client(self.bucket)

    def put(self, key, data):
        self.container.upload_blob(key, data, overwrite=True)

    def get(self, key):
        return self.container.download_blob(key).readall()

    def keys(self, prefix):
        return [blob.name for blob in self.container.list_blobs(name_starts_with=prefix)]
