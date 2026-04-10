/** API client for DJI Dock3 platform backend. */

import axios from "axios";
import type { Device, DeviceOSD, DockState, Mission, MediaFile, ProcessingTask, WebODMStatus, ProcessingNode } from "../types/device";

const api = axios.create({
  baseURL: "/api/v1",
  timeout: 15000,
});

// ---- Devices ----

export async function getDevices(): Promise<{ total: number; devices: Device[] }> {
  const { data } = await api.get("/devices");
  return data;
}

export async function getOnlineDevices(): Promise<{ total: number; devices: Device[] }> {
  const { data } = await api.get("/devices/online");
  return data;
}

export async function getDeviceOSD(sn: string): Promise<DeviceOSD> {
  const { data } = await api.get(`/devices/${sn}/osd`);
  return data;
}

export async function getDockState(sn: string): Promise<DockState> {
  const { data } = await api.get(`/devices/${sn}/dock-state`);
  return data;
}

export async function updateDevice(sn: string, payload: { name?: string }): Promise<Device> {
  const { data } = await api.put(`/devices/${sn}`, payload);
  return data;
}

// ---- Missions ----

export async function getMissions(dockSn?: string): Promise<{ total: number; missions: Mission[] }> {
  const params = dockSn ? { dock_sn: dockSn } : {};
  const { data } = await api.get("/missions", { params });
  return data;
}

export async function createMission(payload: {
  name: string;
  dock_sn: string;
  mission_type?: string;
  auto_flight_speed?: number;
  takeoff_altitude?: number;
  waypoints?: Array<{
    sequence: number;
    latitude: number;
    longitude: number;
    altitude: number;
    speed?: number;
  }>;
}): Promise<Mission> {
  const { data } = await api.post("/missions", payload);
  return data;
}

export async function prepareMission(missionId: string) {
  const { data } = await api.post(`/missions/${missionId}/prepare`);
  return data;
}

export async function executeMission(missionId: string) {
  const { data } = await api.post(`/missions/${missionId}/execute`);
  return data;
}

export async function pauseMission(missionId: string) {
  const { data } = await api.post(`/missions/${missionId}/pause`);
  return data;
}

export async function resumeMission(missionId: string) {
  const { data } = await api.post(`/missions/${missionId}/resume`);
  return data;
}

export async function cancelMission(missionId: string) {
  const { data } = await api.post(`/missions/${missionId}/cancel`);
  return data;
}

// ---- Livestream ----

export async function startLivestream(payload: {
  dock_sn: string;
  drone_sn: string;
  video_id?: string;
  url_type?: number;
  url?: string;
}) {
  const { data } = await api.post("/livestream/start", payload);
  return data;
}

export async function stopLivestream(payload: {
  dock_sn: string;
  drone_sn: string;
  video_id?: string;
}) {
  const { data } = await api.post("/livestream/stop", payload);
  return data;
}

// ---- Dock Control ----

export async function dockControl(action: string, dockSn: string, extra?: Record<string, unknown>) {
  const { data } = await api.post(`/control/dock/${action}`, { dock_sn: dockSn, ...extra });
  return data;
}

// ---- DRC (Drone Remote Control) ----

export async function enterDRC(dockSn: string) {
  const { data } = await api.post("/control/drc/enter", { dock_sn: dockSn });
  return data;
}

export async function exitDRC(dockSn: string) {
  const { data } = await api.post("/control/drc/exit", { dock_sn: dockSn });
  return data;
}

export async function sendStick(dockSn: string, x: number, y: number, z: number, w: number) {
  const { data } = await api.post("/control/drc/stick", { dock_sn: dockSn, x, y, z, w });
  return data;
}

export async function flyToPoint(dockSn: string, lat: number, lon: number, alt: number, speed?: number) {
  const { data } = await api.post("/control/drc/flyto", {
    dock_sn: dockSn,
    latitude: lat,
    longitude: lon,
    altitude: alt,
    speed: speed ?? 5.0,
  });
  return data;
}

export async function controlGimbal(dockSn: string, pitch: number, yaw: number) {
  const { data } = await api.post("/control/drc/gimbal", { dock_sn: dockSn, pitch, yaw });
  return data;
}

export async function takePhoto(dockSn: string) {
  const { data } = await api.post("/control/drc/photo", { dock_sn: dockSn });
  return data;
}

// ---- Media ----

export async function getMedia(params?: { mission_id?: string; drone_sn?: string; limit?: number; offset?: number }) {
  const { data } = await api.get("/media", { params });
  return data as { total: number; files: MediaFile[] };
}

// ---- WebODM Processing ----

export async function getWebODMStatus(): Promise<WebODMStatus> {
  const { data } = await api.get("/webodm/status");
  return data;
}

export async function getProcessingNodes(): Promise<ProcessingNode[]> {
  const { data } = await api.get("/webodm/nodes");
  return data;
}

export async function getProcessingOptions(): Promise<Array<{ name: string; help: string; type: string; value: string; domain: string[] }>> {
  const { data } = await api.get("/webodm/options");
  return data;
}

export async function getProcessingTasks(params?: {
  limit?: number;
  offset?: number;
  mission_id?: string;
}): Promise<{ total: number; tasks: ProcessingTask[] }> {
  const { data } = await api.get("/webodm/tasks", { params });
  return data;
}

export async function getProcessingTask(taskId: string): Promise<ProcessingTask> {
  const { data } = await api.get(`/webodm/tasks/${taskId}`);
  return data;
}

export async function createProcessingTask(payload: {
  name: string;
  mission_id?: string;
  file_ids?: string[];
  options?: Array<{ name: string; value: string | number | boolean }>;
}): Promise<ProcessingTask> {
  const { data } = await api.post("/webodm/tasks", payload);
  return data;
}

export async function cancelProcessingTask(taskId: string) {
  const { data } = await api.post(`/webodm/tasks/${taskId}/cancel`);
  return data;
}

export async function retryProcessingTask(taskId: string, options?: Array<{ name: string; value: string | number | boolean }>) {
  const { data } = await api.post(`/webodm/tasks/${taskId}/retry`, options ? { options } : {});
  return data;
}

export async function deleteProcessingTask(taskId: string) {
  const { data } = await api.delete(`/webodm/tasks/${taskId}`);
  return data;
}

export async function getProcessingLogs(taskId: string, line: number = 0): Promise<{ lines: string[]; next_line: number }> {
  const { data } = await api.get(`/webodm/tasks/${taskId}/logs`, { params: { line } });
  return data;
}

export async function getTaskAssets(taskId: string): Promise<{ assets: string[] }> {
  const { data } = await api.get(`/webodm/tasks/${taskId}/assets`);
  return data;
}

export function getAssetDownloadUrl(taskId: string, assetName: string): string {
  return `/api/v1/webodm/tasks/${taskId}/download/${assetName}`;
}

export async function getTileInfo(taskId: string, layer: string = "orthophoto"): Promise<{ tile_url: string; tile_json: Record<string, unknown> }> {
  const { data } = await api.get(`/webodm/tasks/${taskId}/tiles/${layer}`);
  return data;
}

export default api;
