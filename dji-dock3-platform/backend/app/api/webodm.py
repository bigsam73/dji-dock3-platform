"""WebODM processing API endpoints.

Provides a REST interface for:
- Creating processing tasks from DJI mission images
- Monitoring processing progress
- Downloading results (orthophoto, point cloud, 3D model, etc.)
- Managing WebODM connection and processing nodes
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse
from loguru import logger

from app.schemas.webodm import (
    CreateProcessingTaskRequest,
    RetryProcessingTaskRequest,
    ProcessingTaskResponse,
    ProcessingTaskListResponse,
    WebODMStatusResponse,
    ProcessingNodeInfo,
    AssetDownloadResponse,
)
from app.services.webodm_client import webodm_client
from app.services.webodm_pipeline import (
    create_processing_task,
    cancel_processing_task,
    retry_processing_task,
    get_processing_task,
    list_processing_tasks,
    delete_processing_task,
    get_task_logs,
)

router = APIRouter(prefix="/webodm", tags=["WebODM Processing"])


# ---- Server status ----

@router.get("/status", response_model=WebODMStatusResponse)
async def check_webodm_status():
    """Check WebODM server connection status and info."""
    info = await webodm_client.check_connection()
    return WebODMStatusResponse(
        connected=info.get("connected", False),
        url=info.get("url", ""),
        processing_nodes=info.get("processing_nodes", 0),
    )


@router.get("/nodes", response_model=list[ProcessingNodeInfo])
async def list_nodes():
    """List all WebODM processing nodes."""
    try:
        nodes = await webodm_client.list_processing_nodes()
        return [
            ProcessingNodeInfo(
                id=n["id"],
                hostname=n.get("hostname", ""),
                port=n.get("port", 3000),
                label=n.get("label", ""),
                queue_count=n.get("queue_count", 0),
                online=n.get("online", False),
            )
            for n in nodes
        ]
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Cannot reach WebODM: {e}")


@router.get("/options")
async def get_processing_options():
    """Get available processing options from WebODM nodes."""
    try:
        return await webodm_client.get_processing_options()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Cannot reach WebODM: {e}")


# ---- Processing tasks CRUD ----

@router.post("/tasks", response_model=ProcessingTaskResponse)
async def create_task(request: CreateProcessingTaskRequest):
    """Create a new processing task.

    Provide either `mission_id` to process all photos from a DJI mission,
    or `file_ids` to process specific media files.
    """
    if not request.mission_id and not request.file_ids:
        raise HTTPException(
            status_code=400,
            detail="Either mission_id or file_ids must be provided",
        )

    try:
        options = [{"name": o.name, "value": o.value} for o in request.options] if request.options else None
        task = await create_processing_task(
            name=request.name,
            mission_id=request.mission_id,
            file_ids=request.file_ids,
            options=options,
        )
        return ProcessingTaskResponse.model_validate(task)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to create processing task: {}", e)
        raise HTTPException(status_code=500, detail=f"Failed to create task: {e}")


@router.get("/tasks", response_model=ProcessingTaskListResponse)
async def list_tasks(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    mission_id: str | None = None,
):
    """List processing tasks with optional filtering."""
    tasks, total = await list_processing_tasks(limit=limit, offset=offset, mission_id=mission_id)
    return ProcessingTaskListResponse(
        total=total,
        tasks=[ProcessingTaskResponse.model_validate(t) for t in tasks],
    )


@router.get("/tasks/{task_id}", response_model=ProcessingTaskResponse)
async def get_task(task_id: str):
    """Get processing task details."""
    task = await get_processing_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Processing task not found")
    return ProcessingTaskResponse.model_validate(task)


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    """Cancel a running processing task."""
    success = await cancel_processing_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Processing task not found")
    return {"message": "Task cancelled"}


@router.post("/tasks/{task_id}/retry", response_model=ProcessingTaskResponse)
async def retry_task(task_id: str, request: RetryProcessingTaskRequest | None = None):
    """Retry a failed or cancelled processing task."""
    try:
        options = None
        if request and request.options:
            options = [{"name": o.name, "value": o.value} for o in request.options]
        task = await retry_processing_task(task_id, options=options)
        return ProcessingTaskResponse.model_validate(task)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/tasks/{task_id}")
async def remove_task(task_id: str):
    """Delete a processing task and clean up WebODM resources."""
    success = await delete_processing_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Processing task not found")
    return {"message": "Task deleted"}


# ---- Processing logs ----

@router.get("/tasks/{task_id}/logs")
async def get_logs(task_id: str, line: int = Query(0, ge=0)):
    """Get processing console output from WebODM."""
    logs = await get_task_logs(task_id, line=line)
    return {"lines": logs, "next_line": line + len(logs)}


# ---- Result downloads ----

@router.get("/tasks/{task_id}/assets")
async def list_assets(task_id: str):
    """List available downloadable assets for a completed task."""
    task = await get_processing_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Processing task not found")
    return {"assets": task.available_assets or []}


@router.get("/tasks/{task_id}/download/{asset_name}")
async def download_asset(task_id: str, asset_name: str):
    """Get download URL for a processing result asset.

    Redirects to the WebODM download URL for the specified asset.
    Available assets include: orthophoto.tif, georeferenced_model.las,
    textured_model.zip, dsm.tif, dtm.tif, all.zip
    """
    task = await get_processing_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Processing task not found")
    if not task.webodm_project_id or not task.webodm_task_id:
        raise HTTPException(status_code=400, detail="Task has no WebODM reference")

    try:
        url = await webodm_client.get_asset_download_url(
            task.webodm_project_id, task.webodm_task_id, asset_name
        )
        return RedirectResponse(url=url)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Asset not available: {e}")


@router.get("/tasks/{task_id}/tiles/{layer}")
async def get_tile_info(task_id: str, layer: str = "orthophoto"):
    """Get TMS tile URL pattern and TileJSON metadata for map visualization.

    layer can be 'orthophoto', 'dsm', or 'dtm'.
    """
    task = await get_processing_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Processing task not found")
    if not task.webodm_project_id or not task.webodm_task_id:
        raise HTTPException(status_code=400, detail="Task has no WebODM reference")

    if layer not in ("orthophoto", "dsm", "dtm"):
        raise HTTPException(status_code=400, detail="Layer must be orthophoto, dsm, or dtm")

    try:
        tile_url = await webodm_client.get_tile_url(
            task.webodm_project_id, task.webodm_task_id, layer
        )
        tile_json = await webodm_client.get_tile_json(
            task.webodm_project_id, task.webodm_task_id, layer
        )
        return {"tile_url": tile_url, "tile_json": tile_json}
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Tile data not available: {e}")
