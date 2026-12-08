import os

import boto3


class Amazon:
    name = "AWS S3"

    def __init__(self):
        self.bucket = os.environ.get("AWS_BUCKET", "chunk-store-aws")
        self.client = boto3.client("s3", region_name=os.environ.get("AWS_REGION", "eu-north-1"))

    def put(self, key, data):
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data)

    def get(self, key):
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def keys(self, prefix):
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix)
        return [obj["Key"] for page in pages for obj in page.get("Contents", [])]
