"""
Storage utilities using MinIO (S3-compatible)
Handles file upload/download to object storage
"""
import os
from pathlib import Path
from typing import Optional, BinaryIO
from minio import Minio
from minio.error import S3Error
from config import settings
from .exceptions import StorageError
from .logger import get_logger

logger = get_logger(__name__)


class StorageClient:
    """MinIO storage client for handling file operations"""

    def __init__(self):
        """Initialize MinIO client"""
        if not settings:
            raise StorageError("Settings not loaded")

        try:
            self.client = Minio(
                settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_secure,
            )
            self.bucket_name = settings.minio_bucket_name

            # Create bucket if it doesn't exist
            self._ensure_bucket_exists()

            logger.info(f"Storage client initialized: bucket={self.bucket_name}")

        except Exception as e:
            raise StorageError(f"Failed to initialize storage client: {str(e)}")

    def _ensure_bucket_exists(self):
        """Create bucket if it doesn't exist"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created bucket: {self.bucket_name}")
            else:
                logger.debug(f"Bucket exists: {self.bucket_name}")
        except S3Error as e:
            raise StorageError(f"Failed to check/create bucket: {str(e)}")

    def upload_file(
        self,
        file_path: str,
        object_name: Optional[str] = None,
        content_type: Optional[str] = None,
    ) -> str:
        """
        Upload file to storage

        Args:
            file_path: Local file path
            object_name: Name in storage (defaults to filename)
            content_type: MIME type

        Returns:
            Object name in storage

        Raises:
            StorageError: If upload fails
        """
        if not os.path.exists(file_path):
            raise StorageError(f"File not found: {file_path}")

        if object_name is None:
            object_name = os.path.basename(file_path)

        try:
            # Determine content type if not provided
            if content_type is None:
                ext = Path(file_path).suffix.lower()
                content_type_map = {
                    ".mp4": "video/mp4",
                    ".mp3": "audio/mpeg",
                    ".pdf": "application/pdf",
                    ".srt": "text/plain",
                }
                content_type = content_type_map.get(ext, "application/octet-stream")

            self.client.fput_object(
                self.bucket_name,
                object_name,
                file_path,
                content_type=content_type,
            )

            logger.info(f"Uploaded file: {file_path} -> {object_name}")
            return object_name

        except S3Error as e:
            raise StorageError(f"Failed to upload file: {str(e)}")

    def download_file(self, object_name: str, file_path: str) -> str:
        """
        Download file from storage

        Args:
            object_name: Name in storage
            file_path: Local destination path

        Returns:
            Local file path

        Raises:
            StorageError: If download fails
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            self.client.fget_object(
                self.bucket_name,
                object_name,
                file_path,
            )

            logger.info(f"Downloaded file: {object_name} -> {file_path}")
            return file_path

        except S3Error as e:
            raise StorageError(f"Failed to download file: {str(e)}")

    def delete_file(self, object_name: str) -> bool:
        """
        Delete file from storage

        Args:
            object_name: Name in storage

        Returns:
            True if successful

        Raises:
            StorageError: If deletion fails
        """
        try:
            self.client.remove_object(self.bucket_name, object_name)
            logger.info(f"Deleted file: {object_name}")
            return True

        except S3Error as e:
            raise StorageError(f"Failed to delete file: {str(e)}")

    def get_url(self, object_name: str, expires_seconds: int = 3600) -> str:
        """
        Get presigned URL for file

        Args:
            object_name: Name in storage
            expires_seconds: URL expiration time

        Returns:
            Presigned URL

        Raises:
            StorageError: If URL generation fails
        """
        try:
            from datetime import timedelta

            url = self.client.presigned_get_object(
                self.bucket_name,
                object_name,
                expires=timedelta(seconds=expires_seconds),
            )

            logger.debug(f"Generated URL for: {object_name}")
            return url

        except S3Error as e:
            raise StorageError(f"Failed to generate URL: {str(e)}")

    def file_exists(self, object_name: str) -> bool:
        """
        Check if file exists in storage

        Args:
            object_name: Name in storage

        Returns:
            True if file exists
        """
        try:
            self.client.stat_object(self.bucket_name, object_name)
            return True
        except S3Error:
            return False

    def list_files(self, prefix: Optional[str] = None) -> list:
        """
        List files in storage

        Args:
            prefix: Filter by prefix

        Returns:
            List of object names
        """
        try:
            objects = self.client.list_objects(
                self.bucket_name,
                prefix=prefix,
                recursive=True,
            )

            file_list = [obj.object_name for obj in objects]
            logger.debug(f"Listed {len(file_list)} files")
            return file_list

        except S3Error as e:
            raise StorageError(f"Failed to list files: {str(e)}")


# Global storage client instance
_storage_client = None


def get_storage_client() -> StorageClient:
    """Get or create storage client singleton"""
    global _storage_client

    if _storage_client is None:
        _storage_client = StorageClient()

    return _storage_client


__all__ = ["StorageClient", "get_storage_client"]
