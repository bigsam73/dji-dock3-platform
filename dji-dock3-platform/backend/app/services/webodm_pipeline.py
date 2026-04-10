"""WebODM processing pipeline orchestration.

Handles the full lifecycle:
  1. Collect media files from MinIO (by mission or file IDs)
  2. Create a WebODM project + task
  3. Upload images to WebODM
  4. Monitor processing progress
  5. Collect result URLs on completion

This service uses asyncio background tasks (not Celery) to keep the stack simple.
"""

import asyncio
import json
import tempfile
import uuid
from pathlib import Path

import boto3
from loguru import logger
from sqlalchemy import select, func

from app.config import get_settings
from app.database import async_session
from app.models.media import MediaFile
from app.models.webodm import ProcessingTask, ProcessingStatus
from app.services.webodm_client import webodm_client
from app.websocket.manager import ws_manager

# Registry of active background processing loops
_active_monitors: dict[str, asyncio.Task] = {}


def _get_s3_client():
    """Create a boto3 S3 client for MinIO."""
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
    )


async def create_processing_task(
    name: str,
    mission_id: str | None = None,
    file_ids: list[str] | None = None,
    options: list[dict] | None = None,
    auto_triggered: bool = False,
) -> ProcessingTask:
    """Create a new processing pipeline task and kick off background processing.

    Either mission_id or file_ids must be provided. If mission_id is given,
    all photos for that mission are used.
    """
    settings = get_settings()
    task_id = str(uuid.uuid4())

    # Resolve processing options
    if options is None:
        try:
            options = json.loads(settings.webodm_default_options)
        except (json.JSONDecodeError, TypeError):
            options = []

    # Count images we'll process
    async with async_session() as session:
        if mission_id:
            count_result = await session.execute(
                select(func.count(MediaFile.id)).where(
                    MediaFile.mission_id == mission_id,
                    MediaFile.is_uploaded == True,
                )
            )
            image_count = count_result.scalar() or 0

            # Get drone/dock info from first media file
            first_file = await session.execute(
                select(MediaFile).where(MediaFile.mission_id == mission_id).limit(1)
            )
            first = first_file.scalar_one_or_none()
            drone_sn = first.drone_sn if first else None
            dock_sn = first.dock_sn if first else None
        elif file_ids:
            image_count = len(file_ids)
            first_file = await session.execute(
                select(MediaFile).where(MediaFile.file_id == file_ids[0])
            )
            first = first_file.scalar_one_or_none()
            drone_sn = first.drone_sn if first else None
            dock_sn = first.dock_sn if first else None
            mission_id = first.mission_id if first else None
        else:
            raise ValueError("Either mission_id or file_ids must be provided")

        if image_count < 2:
            raise ValueError(f"At least 2 images are required for processing. Found {image_count}")

        # Create DB record
        processing_task = ProcessingTask(
            task_id=task_id,
            name=name,
            mission_id=mission_id,
            status=ProcessingStatus.PENDING,
            processing_options=options,
            auto_triggered=auto_triggered,
            image_count=image_count,
            drone_sn=drone_sn,
            dock_sn=dock_sn,
        )
        session.add(processing_task)
        await session.commit()
        await session.refresh(processing_task)

    logger.info(
        "Created processing task: task_id={}, mission_id={}, images={}",
        task_id, mission_id, image_count,
    )

    # Launch background pipeline
    bg_task = asyncio.create_task(_run_pipeline(task_id, mission_id, file_ids, options))
    _active_monitors[task_id] = bg_task

    return processing_task


async def _run_pipeline(
    task_id: str,
    mission_id: str | None,
    file_ids: list[str] | None,
    options: list[dict],
):
    """Background pipeline: download from MinIO -> upload to WebODM -> monitor."""
    try:
        # Phase 1: Download images from MinIO to temp dir
        await _update_status(task_id, ProcessingStatus.DOWNLOADING)
        await _broadcast_progress(task_id, ProcessingStatus.DOWNLOADING, 0)

        image_paths = await _download_images_from_minio(task_id, mission_id, file_ids)

        if len(image_paths) < 2:
            raise ValueError(f"Only {len(image_paths)} images downloaded, need at least 2")

        # Phase 2: Create WebODM project and upload images
        await _update_status(task_id, ProcessingStatus.UPLOADING)
        await _broadcast_progress(task_id, ProcessingStatus.UPLOADING, 0)

        # Get task name for project
        async with async_session() as session:
            result = await session.execute(
                select(ProcessingTask).where(ProcessingTask.task_id == task_id)
            )
            ptask = result.scalar_one()
            task_name = ptask.name

        # Create WebODM project
        project = await webodm_client.create_project(
            name=f"[DJI] {task_name}",
            description=f"Auto-processed from DJI Dock3 Platform. Mission: {mission_id or 'manual'}",
        )
        project_id = project["id"]

        await _update_webodm_ids(task_id, project_id=project_id)

        # Upload images to WebODM (chunked for large datasets)
        webodm_task = await webodm_client.create_task_chunked(
            project_id=project_id,
            image_paths=image_paths,
            name=task_name,
            options=options,
            chunk_size=30,
        )
        webodm_task_id = webodm_task["id"]

        await _update_webodm_ids(task_id, project_id=project_id, webodm_task_id=webodm_task_id)
        await _update_upload_count(task_id, len(image_paths))

        logger.info("Images uploaded to WebODM. project={}, task={}", project_id, webodm_task_id)

        # Phase 3: Monitor processing
        await _update_status(task_id, ProcessingStatus.QUEUED)
        await _broadcast_progress(task_id, ProcessingStatus.QUEUED, 0)

        await _monitor_processing(task_id, project_id, webodm_task_id)

    except Exception as e:
        logger.error("Pipeline failed for task {}: {}", task_id, e)
        await _update_status(task_id, ProcessingStatus.FAILED, error=str(e))
        await _broadcast_progress(task_id, ProcessingStatus.FAILED, 0, error=str(e))
    finally:
        _active_monitors.pop(task_id, None)


async def _download_images_from_minio(
    task_id: str,
    mission_id: str | None,
    file_ids: list[str] | None,
) -> list[Path]:
    """Download media files from MinIO to a temporary directory."""
    settings = get_settings()
    s3 = _get_s3_client()
    temp_dir = Path(tempfile.mkdtemp(prefix=f"webodm_{task_id[:8]}_"))

    async with async_session() as session:
        if mission_id:
            result = await session.execute(
                select(MediaFile).where(
                    MediaFile.mission_id == mission_id,
                    MediaFile.is_uploaded == True,
                )
            )
        else:
            result = await session.execute(
                select(MediaFile).where(MediaFile.file_id.in_(file_ids))
            )
        files = list(result.scalars().all())

    image_paths = []
    total = len(files)

    for idx, media_file in enumerate(files):
        if not media_file.file_path:
            logger.warning("Skipping file with no path: {}", media_file.file_name)
            continue

        local_path = temp_dir / media_file.file_name
        try:
            # Run S3 download in thread pool to not block the event loop
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda fp=media_file.file_path, lp=str(local_path): s3.download_file(
                    settings.s3_bucket_name, fp, lp
                ),
            )
            image_paths.append(local_path)

            # Update progress
            progress = ((idx + 1) / total) * 100
            await _broadcast_progress(task_id, ProcessingStatus.DOWNLOADING, progress)

        except Exception as e:
            logger.warning("Failed to download {}: {}", media_file.file_name, e)

    logger.info("Downloaded {}/{} images to {}", len(image_paths), total, temp_dir)
    return image_paths


async def _monitor_processing(task_id: str, project_id: int, webodm_task_id: str):
    """Poll WebODM task status until completion or failure."""

    # WebODM status codes
    STATUS_QUEUED = 10
    STATUS_RUNNING = 20
    STATUS_FAILED = 30
    STATUS_COMPLETED = 40
    STATUS_CANCELED = 50

    poll_interval = 5  # seconds
    max_polls = 43200  # ~60 hours max at 5s intervals

    for _ in range(max_polls):
        await asyncio.sleep(poll_interval)

        try:
            task_info = await webodm_client.get_task(project_id, webodm_task_id)
        except Exception as e:
            logger.warning("Failed to poll WebODM task {}: {}", webodm_task_id, e)
            continue

        status = task_info.get("status")
        running_progress = task_info.get("running_progress", 0) * 100
        processing_time = task_info.get("processing_time", 0)

        if status == STATUS_RUNNING:
            await _update_status(task_id, ProcessingStatus.PROCESSING)
            await _broadcast_progress(task_id, ProcessingStatus.PROCESSING, running_progress)
            # Slow down polling if actively processing
            poll_interval = 10

        elif status == STATUS_COMPLETED:
            logger.info("WebODM task {} completed!", webodm_task_id)
            await _handle_completion(task_id, project_id, webodm_task_id, processing_time)
            return

        elif status == STATUS_FAILED:
            error = task_info.get("last_error", "Unknown processing error")
            logger.error("WebODM task {} failed: {}", webodm_task_id, error)
            await _update_status(task_id, ProcessingStatus.FAILED, error=error)
            await _broadcast_progress(task_id, ProcessingStatus.FAILED, 0, error=error)
            return

        elif status == STATUS_CANCELED:
            logger.info("WebODM task {} was cancelled", webodm_task_id)
            await _update_status(task_id, ProcessingStatus.CANCELLED)
            await _broadcast_progress(task_id, ProcessingStatus.CANCELLED, 0)
            return

        elif status == STATUS_QUEUED:
            await _broadcast_progress(task_id, ProcessingStatus.QUEUED, 0)

    logger.error("Monitoring timeout for task {}", task_id)
    await _update_status(task_id, ProcessingStatus.FAILED, error="Processing monitoring timed out")


async def _handle_completion(
    task_id: str, project_id: int, webodm_task_id: str, processing_time: int
):
    """Handle successful processing completion: gather result URLs."""
    try:
        assets = await webodm_client.get_available_assets(project_id, webodm_task_id)

        # Build result URLs
        result_urls = {}
        asset_url_map = {
            "orthophoto.tif": "orthophoto_url",
            "georeferenced_model.las": "pointcloud_url",
            "textured_model.zip": "model_3d_url",
        }

        for asset_name, field in asset_url_map.items():
            if asset_name in assets:
                url = await webodm_client.get_asset_download_url(
                    project_id, webodm_task_id, asset_name
                )
                result_urls[field] = url

        # Get tile URLs for map display
        try:
            ortho_tile_url = await webodm_client.get_tile_url(project_id, webodm_task_id, "orthophoto")
            result_urls["orthophoto_tiles"] = ortho_tile_url
        except Exception:
            pass

        try:
            dsm_url = await webodm_client.get_asset_download_url(project_id, webodm_task_id, "dsm.tif")
            result_urls["dsm_url"] = dsm_url
        except Exception:
            pass

        try:
            dtm_url = await webodm_client.get_asset_download_url(project_id, webodm_task_id, "dtm.tif")
            result_urls["dtm_url"] = dtm_url
        except Exception:
            pass

        # Update database
        async with async_session() as session:
            res = await session.execute(
                select(ProcessingTask).where(ProcessingTask.task_id == task_id)
            )
            ptask = res.scalar_one()
            ptask.status = ProcessingStatus.COMPLETED
            ptask.progress = 100.0
            ptask.available_assets = assets
            ptask.processing_time_ms = processing_time
            ptask.orthophoto_url = result_urls.get("orthophoto_url")
            ptask.pointcloud_url = result_urls.get("pointcloud_url")
            ptask.model_3d_url = result_urls.get("model_3d_url")
            ptask.dsm_url = result_urls.get("dsm_url")
            ptask.dtm_url = result_urls.get("dtm_url")
            await session.commit()

        await _broadcast_progress(task_id, ProcessingStatus.COMPLETED, 100, assets=assets)
        logger.info("Processing task {} completed with assets: {}", task_id, assets)

    except Exception as e:
        logger.error("Failed to collect results for task {}: {}", task_id, e)
        await _update_status(task_id, ProcessingStatus.FAILED, error=f"Result collection failed: {e}")


# ---- Task management ----

async def cancel_processing_task(task_id: str) -> bool:
    """Cancel an in-progress processing task."""
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if not ptask:
            return False

        # Cancel WebODM task if it exists
        if ptask.webodm_project_id and ptask.webodm_task_id:
            try:
                await webodm_client.cancel_task(ptask.webodm_project_id, ptask.webodm_task_id)
            except Exception as e:
                logger.warning("Failed to cancel WebODM task: {}", e)

        ptask.status = ProcessingStatus.CANCELLED
        await session.commit()

    # Cancel background monitor
    bg_task = _active_monitors.pop(task_id, None)
    if bg_task:
        bg_task.cancel()

    await _broadcast_progress(task_id, ProcessingStatus.CANCELLED, 0)
    return True


async def retry_processing_task(task_id: str, options: list[dict] | None = None) -> ProcessingTask:
    """Retry a failed processing task."""
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if not ptask:
            raise ValueError(f"Processing task {task_id} not found")

        if ptask.status not in (ProcessingStatus.FAILED, ProcessingStatus.CANCELLED):
            raise ValueError(f"Can only retry failed/cancelled tasks, current: {ptask.status}")

        # If WebODM task exists, try restarting it
        if ptask.webodm_project_id and ptask.webodm_task_id:
            try:
                await webodm_client.restart_task(ptask.webodm_project_id, ptask.webodm_task_id)
                ptask.status = ProcessingStatus.QUEUED
                ptask.progress = 0.0
                ptask.last_error = None
                if options:
                    ptask.processing_options = options
                await session.commit()
                await session.refresh(ptask)

                # Restart monitoring
                bg_task = asyncio.create_task(
                    _monitor_processing(task_id, ptask.webodm_project_id, ptask.webodm_task_id)
                )
                _active_monitors[task_id] = bg_task
                return ptask
            except Exception as e:
                logger.warning("Failed to restart WebODM task, re-running full pipeline: {}", e)

        # Full pipeline re-run
        new_options = options or ptask.processing_options or []
        ptask.status = ProcessingStatus.PENDING
        ptask.progress = 0.0
        ptask.last_error = None
        ptask.webodm_project_id = None
        ptask.webodm_task_id = None
        if options:
            ptask.processing_options = options
        await session.commit()
        await session.refresh(ptask)

    # Re-launch pipeline
    bg_task = asyncio.create_task(
        _run_pipeline(task_id, ptask.mission_id, None, new_options)
    )
    _active_monitors[task_id] = bg_task
    return ptask


async def get_processing_task(task_id: str) -> ProcessingTask | None:
    """Get a single processing task."""
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        return result.scalar_one_or_none()


async def list_processing_tasks(
    limit: int = 50, offset: int = 0, mission_id: str | None = None
) -> tuple[list[ProcessingTask], int]:
    """List processing tasks with optional filtering."""
    async with async_session() as session:
        query = select(ProcessingTask)
        if mission_id:
            query = query.where(ProcessingTask.mission_id == mission_id)

        # Count
        count_query = select(func.count(ProcessingTask.id))
        if mission_id:
            count_query = count_query.where(ProcessingTask.mission_id == mission_id)
        count_result = await session.execute(count_query)
        total = count_result.scalar() or 0

        # Results
        result = await session.execute(
            query.order_by(ProcessingTask.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total


async def delete_processing_task(task_id: str) -> bool:
    """Delete a processing task and optionally clean up WebODM resources."""
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if not ptask:
            return False

        # Clean up WebODM
        if ptask.webodm_project_id:
            try:
                await webodm_client.delete_project(ptask.webodm_project_id)
            except Exception as e:
                logger.warning("Failed to delete WebODM project {}: {}", ptask.webodm_project_id, e)

        # Cancel background task if running
        bg_task = _active_monitors.pop(task_id, None)
        if bg_task:
            bg_task.cancel()

        await session.delete(ptask)
        await session.commit()
        return True


async def get_task_logs(task_id: str, line: int = 0) -> list[str]:
    """Get processing console output from WebODM."""
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if not ptask or not ptask.webodm_project_id or not ptask.webodm_task_id:
            return []

    return await webodm_client.get_task_output(
        ptask.webodm_project_id, ptask.webodm_task_id, line=line
    )


# ---- Auto-trigger on mission completion ----

async def auto_process_mission(mission_id: str, drone_sn: str | None = None):
    """Automatically trigger processing when a mapping mission completes.

    Called from the events handler when all media for a mission has been uploaded.
    """
    settings = get_settings()
    if not settings.webodm_auto_process:
        logger.debug("WebODM auto-process disabled, skipping mission {}", mission_id)
        return

    # Check if already processing this mission
    async with async_session() as session:
        existing = await session.execute(
            select(ProcessingTask).where(
                ProcessingTask.mission_id == mission_id,
                ProcessingTask.status.notin_([
                    ProcessingStatus.FAILED,
                    ProcessingStatus.CANCELLED,
                ]),
            )
        )
        if existing.scalar_one_or_none():
            logger.debug("Mission {} already has an active processing task", mission_id)
            return

    logger.info("Auto-triggering WebODM processing for mission {}", mission_id)
    try:
        await create_processing_task(
            name=f"Auto: Mission {mission_id[:12]}",
            mission_id=mission_id,
            auto_triggered=True,
        )
    except Exception as e:
        logger.error("Auto-process failed for mission {}: {}", mission_id, e)


# ---- Internal helpers ----

async def _update_status(
    task_id: str, status: ProcessingStatus, error: str | None = None
):
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if ptask:
            ptask.status = status
            if error:
                ptask.last_error = error
            await session.commit()


async def _update_webodm_ids(
    task_id: str, project_id: int | None = None, webodm_task_id: str | None = None
):
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if ptask:
            if project_id is not None:
                ptask.webodm_project_id = project_id
            if webodm_task_id is not None:
                ptask.webodm_task_id = webodm_task_id
            await session.commit()


async def _update_upload_count(task_id: str, count: int):
    async with async_session() as session:
        result = await session.execute(
            select(ProcessingTask).where(ProcessingTask.task_id == task_id)
        )
        ptask = result.scalar_one_or_none()
        if ptask:
            ptask.images_uploaded = count
            await session.commit()


async def _broadcast_progress(
    task_id: str,
    status: ProcessingStatus,
    progress: float,
    error: str | None = None,
    assets: list[str] | None = None,
):
    """Broadcast processing progress via WebSocket."""
    await ws_manager.broadcast({
        "type": "event",
        "data": {
            "method": "webodm_progress",
            "payload": {
                "task_id": task_id,
                "status": status.value,
                "progress": round(progress, 1),
                "error": error,
                "assets": assets,
            },
        },
    })
