from fastapi import APIRouter
from services.s3_service import test_s3_connection

router = APIRouter()

@router.get("/storage/test")
def storage_test():
    return test_s3_connection()