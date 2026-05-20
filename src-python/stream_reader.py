"""S3 byte-range reader for direct PDF access.

Optional/experimental — the primary path is qpdf splitting.
Allows reading PDF trailer and individual page content streams
without downloading the full file.
"""

import boto3
from botocore.config import Config


class S3ByteRangeReader:
    """Partial S3 object reader using HTTP Range headers."""

    def __init__(self, bucket, key):
        config = Config(retries={'max_attempts': 3, 'mode': 'standard'})
        self.client = boto3.client('s3', config=config)
        self.bucket = bucket
        self.key = key

    def read_bytes(self, start, end):
        """Read a byte range [start, end) from S3 object."""
        range_header = 'bytes=%d-%d' % (start, end - 1)
        resp = self.client.get_object(
            Bucket=self.bucket,
            Key=self.key,
            Range=range_header
        )
        return resp['Body'].read()

    def get_size(self):
        """Get object size in bytes."""
        resp = self.client.head_object(Bucket=self.bucket, Key=self.key)
        return resp['ContentLength']


def read_trailer(bucket, key):
    """Read the last 1 MB of a PDF from S3 (contains xref table)."""
    reader = S3ByteRangeReader(bucket, key)
    total_size = reader.get_size()
    start = max(0, total_size - 1048576)
    return reader.read_bytes(start, total_size)


def read_page_content_stream(bucket, key, byte_offset, byte_length):
    """Read a specific byte range from an S3 PDF object."""
    reader = S3ByteRangeReader(bucket, key)
    return reader.read_bytes(byte_offset, byte_offset + byte_length)
