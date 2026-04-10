/** Device types and interfaces for the DJI Dock3 platform. */

export interface Device {
  sn: string;
  name: string;
  device_type: "dock" | "drone";
  model: string | null;
  firmware_version: string | null;
  status: "online" | "offline";
  child_sn: string | null;
  latitude: number | null;
  longitude: number | null;
  altitude: number | null;
  workspace_id: string | null;
  domain: number;
  updated_at: string | null;
}

export interface DeviceOSD {
  device_sn: string;
  latitude: number | null;
  longitude: number | null;
  altitude: number | null;
  height: number | null;
  heading: number | null;
  horizontal_speed: number | null;
  vertical_speed: number | null;
  battery_percent: number | null;
  battery_voltage: number | null;
  battery_temperature: number | null;
  flight_mode: number | null;
  is_flying: boolean;
  wind_speed: number | null;
  gimbal_pitch: number | null;
  gimbal_yaw: number | null;
  cover_state: number | null;
  putter_state: number | null;
  charge_state: number | null;
  temperature: number | null;
  humidity: number | null;
}

export interface DockState {
  sn: string;
  name: string;
  status: string;
  cover_state: number | null;
  putter_state: number | null;
  charge_state: number | null;
  temperature: number | null;
  humidity: number | null;
  drone_sn: string | null;
  drone_status: string | null;
  drone_battery: number | null;
  drone_is_flying: boolean;
}

export interface Mission {
  mission_id: string;
  name: string;
  dock_sn: string;
  drone_sn: string | null;
  mission_type: string;
  status: string;
  auto_flight_speed: number | null;
  max_flight_speed: number | null;
  takeoff_altitude: number | null;
  progress: number;
  result_code: number | null;
  result_message: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface MediaFile {
  file_id: string;
  file_name: string;
  file_path: string | null;
  thumbnail_path: string | null;
  media_type: "photo" | "video" | "panorama";
  file_size: number | null;
  drone_sn: string | null;
  mission_id: string | null;
  latitude: number | null;
  longitude: number | null;
  altitude: number | null;
  is_uploaded: boolean;
  created_at: string | null;
}

/** WebODM Processing types */
export interface ProcessingTask {
  task_id: string;
  name: string;
  mission_id: string | null;
  status: "pending" | "downloading" | "uploading" | "queued" | "processing" | "completed" | "failed" | "cancelled";
  progress: number;
  last_error: string | null;
  webodm_project_id: number | null;
  webodm_task_id: string | null;
  processing_options: Array<{ name: string; value: string | number }> | null;
  auto_triggered: boolean;
  image_count: number;
  images_uploaded: number;
  drone_sn: string | null;
  dock_sn: string | null;
  available_assets: string[] | null;
  orthophoto_url: string | null;
  pointcloud_url: string | null;
  model_3d_url: string | null;
  dsm_url: string | null;
  dtm_url: string | null;
  report_url: string | null;
  processing_time_ms: number | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface WebODMStatus {
  connected: boolean;
  url: string;
  version: string | null;
  processing_nodes: number;
  active_tasks: number;
}

export interface ProcessingNode {
  id: number;
  hostname: string;
  port: number;
  label: string;
  queue_count: number;
  online: boolean;
}

/** WebSocket message types */
export interface WSMessage {
  type: "osd" | "device_status" | "event" | "service_reply" | "state";
  data: Record<string, unknown>;
}
