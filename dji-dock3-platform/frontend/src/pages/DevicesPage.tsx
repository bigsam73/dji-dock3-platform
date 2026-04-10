import { useEffect, useState } from "react";
import { Card, Table, Tag, Button, Space, Descriptions, Modal, Input, message } from "antd";
import { ReloadOutlined, EditOutlined } from "@ant-design/icons";
import { useDeviceStore } from "../stores/deviceStore";
import { getDockState, updateDevice } from "../services/api";
import type { Device, DockState } from "../types/device";

export default function DevicesPage() {
  const { devices, osdMap, fetchDevices, loading } = useDeviceStore();
  const [selectedDevice, setSelectedDevice] = useState<Device | null>(null);
  const [dockState, setDockState] = useState<DockState | null>(null);
  const [editModal, setEditModal] = useState(false);
  const [editName, setEditName] = useState("");

  useEffect(() => {
    fetchDevices();
  }, []);

  const loadDockState = async (sn: string) => {
    try {
      const state = await getDockState(sn);
      setDockState(state);
    } catch {
      setDockState(null);
    }
  };

  const handleRename = async () => {
    if (!selectedDevice || !editName) return;
    try {
      await updateDevice(selectedDevice.sn, { name: editName });
      message.success("Device renamed");
      setEditModal(false);
      fetchDevices();
    } catch {
      message.error("Failed to rename");
    }
  };

  const columns = [
    { title: "Name", dataIndex: "name", key: "name" },
    {
      title: "SN",
      dataIndex: "sn",
      key: "sn",
      render: (sn: string) => <code>{sn}</code>,
    },
    {
      title: "Type",
      dataIndex: "device_type",
      key: "device_type",
      render: (t: string) => <Tag color={t === "dock" ? "blue" : "green"}>{t}</Tag>,
    },
    { title: "Model", dataIndex: "model", key: "model" },
    { title: "Firmware", dataIndex: "firmware_version", key: "fw" },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      render: (s: string) => <Tag color={s === "online" ? "success" : "default"}>{s}</Tag>,
    },
    {
      title: "Actions",
      key: "actions",
      render: (_: unknown, record: Device) => (
        <Space>
          <Button
            size="small"
            onClick={() => {
              setSelectedDevice(record);
              if (record.device_type === "dock") loadDockState(record.sn);
            }}
          >
            Details
          </Button>
          <Button
            size="small"
            icon={<EditOutlined />}
            onClick={() => {
              setSelectedDevice(record);
              setEditName(record.name);
              setEditModal(true);
            }}
          />
        </Space>
      ),
    },
  ];

  const coverStateText = (v: number | null) => {
    if (v === null) return "Unknown";
    return v === 0 ? "Closed" : v === 1 ? "Open" : "Half-open";
  };

  return (
    <div>
      <Card
        title="Device Management"
        extra={
          <Button icon={<ReloadOutlined />} onClick={fetchDevices} loading={loading}>
            Refresh
          </Button>
        }
      >
        <Table dataSource={devices} columns={columns} rowKey="sn" size="small" />
      </Card>

      {selectedDevice && !editModal && (
        <Card title={`Device: ${selectedDevice.name}`} style={{ marginTop: 16 }}>
          <Descriptions bordered size="small" column={2}>
            <Descriptions.Item label="SN">{selectedDevice.sn}</Descriptions.Item>
            <Descriptions.Item label="Type">{selectedDevice.device_type}</Descriptions.Item>
            <Descriptions.Item label="Model">{selectedDevice.model}</Descriptions.Item>
            <Descriptions.Item label="Status">
              <Tag color={selectedDevice.status === "online" ? "success" : "default"}>
                {selectedDevice.status}
              </Tag>
            </Descriptions.Item>
            {selectedDevice.child_sn && (
              <Descriptions.Item label="Drone SN">{selectedDevice.child_sn}</Descriptions.Item>
            )}
            {osdMap[selectedDevice.sn] && (
              <>
                <Descriptions.Item label="Battery">
                  {osdMap[selectedDevice.sn].battery_percent ?? "-"}%
                </Descriptions.Item>
                <Descriptions.Item label="Position">
                  {osdMap[selectedDevice.sn].latitude?.toFixed(6)},{" "}
                  {osdMap[selectedDevice.sn].longitude?.toFixed(6)}
                </Descriptions.Item>
                <Descriptions.Item label="Altitude">
                  {osdMap[selectedDevice.sn].altitude?.toFixed(1)}m
                </Descriptions.Item>
              </>
            )}
          </Descriptions>

          {dockState && selectedDevice.device_type === "dock" && (
            <Descriptions bordered size="small" column={2} style={{ marginTop: 12 }} title="Dock State">
              <Descriptions.Item label="Cover">{coverStateText(dockState.cover_state)}</Descriptions.Item>
              <Descriptions.Item label="Putter">
                {dockState.putter_state === 1 ? "Extended" : "Retracted"}
              </Descriptions.Item>
              <Descriptions.Item label="Charging">
                {dockState.charge_state === 1 ? "Yes" : "No"}
              </Descriptions.Item>
              <Descriptions.Item label="Temperature">{dockState.temperature ?? "-"}C</Descriptions.Item>
              <Descriptions.Item label="Humidity">{dockState.humidity ?? "-"}%</Descriptions.Item>
              <Descriptions.Item label="Drone Battery">{dockState.drone_battery ?? "-"}%</Descriptions.Item>
              <Descriptions.Item label="Drone Flying">
                <Tag color={dockState.drone_is_flying ? "warning" : "default"}>
                  {dockState.drone_is_flying ? "Yes" : "No"}
                </Tag>
              </Descriptions.Item>
            </Descriptions>
          )}
        </Card>
      )}

      <Modal
        title="Rename Device"
        open={editModal}
        onOk={handleRename}
        onCancel={() => setEditModal(false)}
      >
        <Input value={editName} onChange={(e) => setEditName(e.target.value)} />
      </Modal>
    </div>
  );
}
