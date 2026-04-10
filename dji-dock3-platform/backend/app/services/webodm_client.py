"""WebODM REST API client.

Handles authentication, project/task management, image upload,
status polling, and result downloading from a self-hosted WebODM server.
"""

import json
from typing import Any, BinaryIO
from pathlib import Path

import httpx
from loguru import logger

from app.config import get_settings


class WebODMClient:
    """Async HTTP client for WebODM REST API."""

    def __init__(self):
        self._token: str | None = None
        self._settings = get_settings()
        self._base_url = self._settings.webodm_url.rstrip("/")

    @property
    def base_url(self) -> str:
        return self._base_url

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._token:
            headers["Authorization"] = f"JWT {self._token}"
        return headers

    async def authenticate(self) -> str:
        """Obtain a JWT token from WebODM. Returns the token string."""
        url = f"{self._base_url}/api/token-auth/"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, data={
                "username": self._settings.webodm_username,
                "password": self._settings.webodm_password,
            })
            resp.raise_for_status()
            data = resp.json()
            self._token = data["token"]
            logger.info("WebODM authenticated successfully")
            return self._token

    async def _ensure_auth(self):
        """Re-authenticate if no token is set."""
        if not self._token:
            await self.authenticate()

    async def _request(self, method: str, path: str, **kwargs) -> Any:
        """Make an authenticated request to WebODM. Auto-retries auth on 403."""
        await self._ensure_auth()
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.request(method, url, headers=self._headers(), **kwargs)
            if resp.status_code == 403:
                # Token expired, re-auth and retry
                logger.warning("WebODM token expired, re-authenticating...")
                await self.authenticate()
                resp = await client.request(method, url, headers=self._headers(), **kwargs)
            resp.raise_for_status()
            if resp.headers.get("content-type", "").startswith("application/json"):
                return resp.json()
            return resp.content

    # ---- Server Info ----

    async def check_connection(self) -> dict:
        """Test connection to WebODM and return basic info."""
        try:
            await self._ensure_auth()
            nodes = await self.list_processing_nodes()
            return {
                "connected": True,
                "url": self._base_url,
                "processing_nodes": len(nodes),
            }
        except Exception as e:
            logger.error("WebODM connection check failed: {}", e)
            return {"connected": False, "url": self._base_url, "error": str(e)}

    # ---- Projects ----

    async def create_project(self, name: str, description: str = "") -> dict:
        """Create a new WebODM project."""
        data = await self._request("POST", "/api/projects/", data={
            "name": name,
            "description": description,
        })
        logger.info("Created WebODM project: id={}, name={}", data["id"], name)
        return data

    async def list_projects(self) -> list[dict]:
        """List all WebODM projects."""
        return await self._request("GET", "/api/projects/")

    async def get_project(self, project_id: int) -> dict:
        """Get a single project."""
        return await self._request("GET", f"/api/projects/{project_id}/")

    async def delete_project(self, project_id: int) -> None:
        """Delete a project and all its tasks."""
        await self._request("DELETE", f"/api/projects/{project_id}/")

    # ---- Tasks ----

    async def create_task(
        self,
        project_id: int,
        images: list[tuple[str, BinaryIO]],
        name: str = "",
        options: list[dict] | None = None,
        auto_processing_node: bool = True,
    ) -> dict:
        """Create a task by uploading images.

        Args:
            project_id: WebODM project ID
            images: List of (filename, file_object) tuples
            name: Task name
            options: Processing options as [{name, value}, ...]
            auto_processing_node: Let WebODM pick a processing node
        """
        await self._ensure_auth()
        url = f"{self._base_url}/api/projects/{project_id}/tasks/"

        # Build multipart files
        files = [("images", (fname, fobj, "image/jpeg")) for fname, fobj in images]
        data = {}
        if name:
            data["name"] = name
        if options:
            data["options"] = json.dumps(options)
        data["auto_processing_node"] = "true" if auto_processing_node else "false"

        async with httpx.AsyncClient(timeout=600) as client:  # Long timeout for uploads
            resp = await client.post(url, headers=self._headers(), files=files, data=data)
            if resp.status_code == 403:
                await self.authenticate()
                resp = await client.post(url, headers=self._headers(), files=files, data=data)
            resp.raise_for_status()
            result = resp.json()
            logger.info("Created WebODM task: id={} in project={}", result.get("id"), project_id)
            return result

    async def create_task_chunked(
        self,
        project_id: int,
        image_paths: list[Path],
        name: str = "",
        options: list[dict] | None = None,
        chunk_size: int = 50,
    ) -> dict:
        """Create a task by uploading images in chunks (for large datasets).

        Uploads in batches to avoid memory issues with many large images.
        First batch creates the task, subsequent batches add images.
        """
        if not image_paths:
            raise ValueError("No images provided")

        task_data = None
        total = len(image_paths)

        for i in range(0, total, chunk_size):
            chunk = image_paths[i:i + chunk_size]
            images = []
            for p in chunk:
                images.append((p.name, open(str(p), "rb")))

            try:
                if task_data is None:
                    # First chunk creates the task
                    task_data = await self.create_task(
                        project_id=project_id,
                        images=images,
                        name=name,
                        options=options,
                    )
                    logger.info("Chunk upload {}/{} - Task created: {}",
                                min(i + chunk_size, total), total, task_data.get("id"))
                else:
                    # Subsequent chunks add images to existing task
                    task_id = task_data["id"]
                    await self._upload_additional_images(project_id, task_id, images)
                    logger.info("Chunk upload {}/{}", min(i + chunk_size, total), total)
            finally:
                for _, fobj in images:
                    fobj.close()

        return task_data

    async def _upload_additional_images(
        self, project_id: int, task_id: str, images: list[tuple[str, BinaryIO]]
    ):
        """Upload additional images to an existing task (before processing starts)."""
        await self._ensure_auth()
        url = f"{self._base_url}/api/projects/{project_id}/tasks/{task_id}/upload/"
        files = [("images", (fname, fobj, "image/jpeg")) for fname, fobj in images]
        async with httpx.AsyncClient(timeout=600) as client:
            resp = await client.post(url, headers=self._headers(), files=files)
            resp.raise_for_status()

    async def get_task(self, project_id: int, task_id: str) -> dict:
        """Get task details including status and progress."""
        return await self._request("GET", f"/api/projects/{project_id}/tasks/{task_id}/")

    async def get_task_output(self, project_id: int, task_id: str, line: int = 0) -> list[str]:
        """Get task console output (processing logs)."""
        data = await self._request(
            "GET", f"/api/projects/{project_id}/tasks/{task_id}/output/",
            params={"line": line},
        )
        return data if isinstance(data, list) else []

    async def cancel_task(self, project_id: int, task_id: str) -> dict:
        """Cancel a running task."""
        return await self._request("POST", f"/api/projects/{project_id}/tasks/{task_id}/cancel/")

    async def restart_task(self, project_id: int, task_id: str) -> dict:
        """Restart a failed/completed/cancelled task."""
        return await self._request("POST", f"/api/projects/{project_id}/tasks/{task_id}/restart/")

    async def remove_task(self, project_id: int, task_id: str) -> dict:
        """Delete a task and all its files."""
        return await self._request("POST", f"/api/projects/{project_id}/tasks/{task_id}/remove/")

    # ---- Results / Downloads ----

    async def get_available_assets(self, project_id: int, task_id: str) -> list[str]:
        """Get list of available downloadable assets for a completed task."""
        task = await self.get_task(project_id, task_id)
        return task.get("available_assets", [])

    async def download_asset(self, project_id: int, task_id: str, asset: str) -> bytes:
        """Download a result asset (orthophoto.tif, georeferenced_model.las, etc.)."""
        await self._ensure_auth()
        url = f"{self._base_url}/api/projects/{project_id}/tasks/{task_id}/download/{asset}"
        async with httpx.AsyncClient(timeout=600) as client:
            resp = await client.get(url, headers=self._headers(), follow_redirects=True)
            resp.raise_for_status()
            return resp.content

    async def get_asset_download_url(self, project_id: int, task_id: str, asset: str) -> str:
        """Get the direct download URL for an asset (for proxying to the frontend)."""
        await self._ensure_auth()
        return (
            f"{self._base_url}/api/projects/{project_id}/tasks/{task_id}/download/{asset}"
            f"?jwt={self._token}"
        )

    async def get_tile_url(self, project_id: int, task_id: str, layer: str = "orthophoto") -> str:
        """Get the TMS tile URL pattern for map display.

        Args:
            layer: 'orthophoto', 'dsm', or 'dtm'
        """
        await self._ensure_auth()
        return (
            f"{self._base_url}/api/projects/{project_id}/tasks/{task_id}"
            f"/{layer}/tiles/{{z}}/{{x}}/{{y}}.png?jwt={self._token}"
        )

    async def get_tile_json(self, project_id: int, task_id: str, layer: str = "orthophoto") -> dict:
        """Get TileJSON metadata for a tile layer."""
        return await self._request(
            "GET",
            f"/api/projects/{project_id}/tasks/{task_id}/{layer}/tiles.json",
        )

    # ---- Processing Nodes ----

    async def list_processing_nodes(self) -> list[dict]:
        """List all processing nodes."""
        return await self._request("GET", "/api/processingnodes/")

    async def get_processing_options(self) -> list[dict]:
        """Get common processing options across all online nodes."""
        return await self._request("GET", "/api/processingnodes/options/")


# Module-level singleton
webodm_client = WebODMClient()
