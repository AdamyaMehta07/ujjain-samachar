
import os
import uuid
import mimetypes
import tempfile
import requests

from pathlib import Path
from urllib.parse import urlparse

import boto3
from pymongo import MongoClient
from dotenv import load_dotenv
from botocore.exceptions import ClientError


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URL = os.getenv("MONGODB_URL")
AWS_REGION = os.getenv("AWS_REGION")
BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")
CLOUDFRONT_DOMAIN = os.getenv("CLOUDFRONT_DOMAIN", "").strip()
CLOUDFRONT_DOMAIN = CLOUDFRONT_DOMAIN.replace(
    "https://", ""
).rstrip("/")

if not all([
    MONGODB_URL,
    AWS_REGION,
    BUCKET_NAME,
    CLOUDFRONT_DOMAIN
]):
    raise ValueError("Required environment variables are missing.")

client = MongoClient(MONGODB_URL)
collection = client["ujjain_samachar"]["news"]

s3_client = boto3.client("s3", region_name=AWS_REGION)


def migrate_news(item):
    original_url = item.get("media")
    news_id = item.get("id", "unknown")

    try:
        with requests.get(
            original_url,
            stream=True,
            timeout=(15, 120)
        ) as response:

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type",
                "application/octet-stream"
            ).split(";")[0].strip()

            extension = Path(
                urlparse(original_url).path
            ).suffix

            if not extension:
                extension = mimetypes.guess_extension(
                    content_type
                ) or ""

            s3_key = f"news/{uuid.uuid4()}{extension}"

            with tempfile.SpooledTemporaryFile(
                max_size=20 * 1024 * 1024
            ) as temp_file:

                for chunk in response.iter_content(
                    chunk_size=1024 * 1024
                ):
                    if chunk:
                        temp_file.write(chunk)

                temp_file.seek(0)

                s3_client.upload_fileobj(
                    temp_file,
                    BUCKET_NAME,
                    s3_key,
                    ExtraArgs={
                        "ContentType": content_type
                    }
                )

        # Verify S3 upload
        s3_client.head_object(
            Bucket=BUCKET_NAME,
            Key=s3_key
        )

        new_url = (
            f"https://{CLOUDFRONT_DOMAIN}/{s3_key}"
        )

        # Update MongoDB only if original URL is unchanged
        result = collection.update_one(
            {
                "_id": item["_id"],
                "media": original_url
            },
            {
                "$set": {
                    "media_original": original_url,
                    "media": new_url
                }
            }
        )

        if result.modified_count == 1:
            print(f"SUCCESS | News ID: {news_id}")
            return "success"

        print(f"SKIPPED | News ID: {news_id}")
        return "skipped"

    except requests.RequestException as e:
        print(f"DOWNLOAD FAILED | News ID: {news_id} | {e}")
        return "failed"

    except ClientError as e:
        print(f"AWS FAILED | News ID: {news_id} | {e}")
        return "failed"

    except Exception as e:
        print(f"ERROR | News ID: {news_id} | {e}")
        return "failed"


def main():
    news_records = list(
        collection.find({
            "media": {
                "$regex": "^https://res\\.cloudinary\\.com/"
            }
        })
    )

    print(f"\nPending Cloudinary records: {len(news_records)}")

    success = 0
    failed = 0
    skipped = 0

    for index, item in enumerate(news_records, start=1):
        print(f"\nProcessing {index}/{len(news_records)}")

        result = migrate_news(item)

        if result == "success":
            success += 1
        elif result == "failed":
            failed += 1
        else:
            skipped += 1

    print("\n========== MIGRATION REPORT ==========")
    print("Successful:", success)
    print("Failed:", failed)
    print("Skipped:", skipped)
    print("======================================")

    client.close()


if __name__ == "__main__":
    main()
