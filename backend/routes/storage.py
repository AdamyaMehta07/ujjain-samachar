
from fastapi import APIRouter, UploadFile, File, HTTPException

from services.s3_service import (
    test_s3_connection,
    upload_file_to_s3
)

router = APIRouter()


@router.get("/storage/test")
def storage_test():
    return test_s3_connection()


@router.post("/storage/upload-test")
async def upload_test_file(file: UploadFile = File(...)):

    content_type = file.content_type or ""

    # Allow images and videos only
    if not (
        content_type.startswith("image/")
        or content_type.startswith("video/")
    ):
        raise HTTPException(
            status_code=400,
            detail="Only image and video files are allowed"
        )

    try:
        file_url = upload_file_to_s3(
            file=file.file,
            filename=file.filename or "upload",
            content_type=content_type
        )

        return {
            "success": True,
            "message": "File uploaded successfully!",
            "file_type": (
                "image" if content_type.startswith("image/")
                else "video"
            ),
            "file_url": file_url
        }

    except Exception as e:
        print("S3 Upload Error:", str(e))

        raise HTTPException(
            status_code=500,
            detail="S3 upload failed. Check backend logs."
        )
