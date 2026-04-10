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

/** WebSocket message types */
export interface WSMessage {
  type: "osd" | "device_status" | "event" | "service_reply" | "state";
  data: Record<string, unknown>;
}
