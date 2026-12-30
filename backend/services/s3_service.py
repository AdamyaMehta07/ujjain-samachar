
import os
import boto3
import uuid

from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path)

s3_client = boto3.client(
    "s3",
    region_name=os.getenv("AWS_REGION")
)

BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")
CLOUDFRONT_DOMAIN = os.getenv("CLOUDFRONT_DOMAIN")


def test_s3_connection():
    try:
        s3_client.head_bucket(Bucket=BUCKET_NAME)

        return {
            "success": True,
            "message": "AWS S3 connected successfully!"
        }

    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }


def upload_file_to_s3(file, filename, content_type):

    extension = Path(filename).suffix

    unique_filename = f"news/{uuid.uuid4()}{extension}"

    s3_client.upload_fileobj(
        file,
        BUCKET_NAME,
        unique_filename,
        ExtraArgs={
            "ContentType": content_type
        }
    )

    file_url = (
        f"https://{CLOUDFRONT_DOMAIN}/{unique_filename}"
    )

    return file_url
