/** Zustand store for device state management. */

import { create } from "zustand";
import type { Device, DeviceOSD, Mission, WSMessage } from "../types/device";
import { getDevices, getMissions } from "../services/api";

interface DeviceStore {
  devices: Device[];
  osdMap: Record<string, DeviceOSD>;
  missions: Mission[];
  selectedDockSn: string | null;
  loading: boolean;

  fetchDevices: () => Promise<void>;
  fetchMissions: () => Promise<void>;
  setSelectedDock: (sn: string | null) => void;
  handleWSMessage: (msg: WSMessage) => void;
}

export const useDeviceStore = create<DeviceStore>((set, get) => ({
  devices: [],
  osdMap: {},
  missions: [],
  selectedDockSn: null,
  loading: false,

  fetchDevices: async () => {
    set({ loading: true });
    try {
      const { devices } = await getDevices();
      set({ devices, loading: false });
    } catch (e) {
      console.error("Failed to fetch devices:", e);
      set({ loading: false });
    }
  },

  fetchMissions: async () => {
    try {
      const { missions } = await getMissions();
      set({ missions });
    } catch (e) {
      console.error("Failed to fetch missions:", e);
    }
  },

  setSelectedDock: (sn) => set({ selectedDockSn: sn }),

  handleWSMessage: (msg) => {
    const state = get();

    if (msg.type === "osd") {
      const data = msg.data as unknown as DeviceOSD;
      set({
        osdMap: { ...state.osdMap, [data.device_sn]: data },
      });
    }

    if (msg.type === "device_status") {
      const { sn, status } = msg.data as { sn: string; status: string };
      set({
        devices: state.devices.map((d) =>
          d.sn === sn ? { ...d, status: status as "online" | "offline" } : d
        ),
      });
    }

    if (msg.type === "event") {
      const { method, payload } = msg.data as {
        device_sn: string;
        method: string;
        payload: Record<string, unknown>;
      };
      if (method === "flighttask_progress") {
        // Update mission progress
        const output = payload.output as { status: string; progress: { percent: number } } | undefined;
        const flightId = payload.flight_id as string;
        if (output) {
          set({
            missions: state.missions.map((m) =>
              m.mission_id === flightId || (m as any).flight_id === flightId
                ? { ...m, status: output.status, progress: output.progress?.percent ?? m.progress }
                : m
            ),
          });
        }
      }
    }
  },
}));
