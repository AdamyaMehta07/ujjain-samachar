
import os
import boto3
from dotenv import load_dotenv

from botocore.exceptions import ClientError

load_dotenv()
s3_client = boto3.client(
    "s3",
    region_name=os.getenv("AWS_REGION")
)

BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")


def test_s3_connection():
    try:
        s3_client.head_bucket(Bucket=BUCKET_NAME)

        return {
            "success": True,
            "message": "AWS S3 connected successfully!"
        }

    except ClientError as e:
        return {
            "success": False,
            "message": str(e)
        }
if __name__ == "__main__":
    result = test_s3_connection()
    print(result)