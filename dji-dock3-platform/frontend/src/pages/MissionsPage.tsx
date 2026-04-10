import { useEffect, useState } from "react";
import {
  Card, Table, Tag, Button, Space, Modal, Form, Input, InputNumber, Select, message, Progress,
} from "antd";
import { PlusOutlined, PlayCircleOutlined, PauseCircleOutlined, StopOutlined } from "@ant-design/icons";
import { useDeviceStore } from "../stores/deviceStore";
import {
  createMission, prepareMission, executeMission, pauseMission, resumeMission, cancelMission,
} from "../services/api";
import type { Mission } from "../types/device";

const statusColorMap: Record<string, string> = {
  draft: "default",
  ready: "processing",
  uploading: "processing",
  executing: "warning",
  paused: "orange",
  completed: "success",
  failed: "error",
  cancelled: "default",
};

export default function MissionsPage() {
  const { missions, devices, fetchMissions } = useDeviceStore();
  const [createModal, setCreateModal] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchMissions();
  }, []);

  const docks = devices.filter((d) => d.device_type === "dock");

  const handleCreate = async (values: any) => {
    try {
      await createMission({
        name: values.name,
        dock_sn: values.dock_sn,
        mission_type: values.mission_type || "waypoint",
        auto_flight_speed: values.auto_flight_speed,
        takeoff_altitude: values.takeoff_altitude,
      });
      message.success("Mission created");
      setCreateModal(false);
      form.resetFields();
      fetchMissions();
    } catch {
      message.error("Failed to create mission");
    }
  };

  const handleAction = async (missionId: string, action: string) => {
    try {
      if (action === "prepare") await prepareMission(missionId);
      else if (action === "execute") await executeMission(missionId);
      else if (action === "pause") await pauseMission(missionId);
      else if (action === "resume") await resumeMission(missionId);
      else if (action === "cancel") await cancelMission(missionId);
      message.success(`Mission ${action} command sent`);
      fetchMissions();
    } catch {
      message.error(`Failed to ${action} mission`);
    }
  };

  const columns = [
    { title: "Name", dataIndex: "name", key: "name" },
    {
      title: "Dock",
      dataIndex: "dock_sn",
      key: "dock_sn",
      render: (sn: string) => <code style={{ fontSize: 11 }}>{sn}</code>,
    },
    { title: "Type", dataIndex: "mission_type", key: "type" },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      render: (s: string) => <Tag color={statusColorMap[s] || "default"}>{s}</Tag>,
    },
    {
      title: "Progress",
      dataIndex: "progress",
      key: "progress",
      render: (p: number, record: Mission) =>
        record.status === "executing" ? (
          <Progress percent={p} size="small" status="active" style={{ width: 120 }} />
        ) : (
          `${p}%`
        ),
    },
    {
      title: "Speed",
      key: "speed",
      render: (_: unknown, r: Mission) => (r.auto_flight_speed ? `${r.auto_flight_speed} m/s` : "-"),
    },
    {
      title: "Actions",
      key: "actions",
      render: (_: unknown, record: Mission) => (
        <Space size="small">
          {record.status === "draft" && (
            <Button size="small" onClick={() => handleAction(record.mission_id, "prepare")}>
              Prepare
            </Button>
          )}
          {record.status === "ready" && (
            <Button
              size="small"
              type="primary"
              icon={<PlayCircleOutlined />}
              onClick={() => handleAction(record.mission_id, "execute")}
            >
              Execute
            </Button>
          )}
          {record.status === "executing" && (
            <Button
              size="small"
              icon={<PauseCircleOutlined />}
              onClick={() => handleAction(record.mission_id, "pause")}
            >
              Pause
            </Button>
          )}
          {record.status === "paused" && (
            <Button
              size="small"
              icon={<PlayCircleOutlined />}
              onClick={() => handleAction(record.mission_id, "resume")}
            >
              Resume
            </Button>
          )}
          {["executing", "paused", "ready"].includes(record.status) && (
            <Button
              size="small"
              danger
              icon={<StopOutlined />}
              onClick={() => handleAction(record.mission_id, "cancel")}
            >
              Cancel
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="Flight Missions"
        extra={
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateModal(true)}>
            New Mission
          </Button>
        }
      >
        <Table dataSource={missions} columns={columns} rowKey="mission_id" size="small" />
      </Card>

      <Modal
        title="Create Flight Mission"
        open={createModal}
        onOk={() => form.submit()}
        onCancel={() => setCreateModal(false)}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="Mission Name" rules={[{ required: true }]}>
            <Input placeholder="Inspection Mission #1" />
          </Form.Item>
          <Form.Item name="dock_sn" label="Dock" rules={[{ required: true }]}>
            <Select placeholder="Select dock">
              {docks.map((d) => (
                <Select.Option key={d.sn} value={d.sn}>
                  {d.name} ({d.sn})
                </Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="mission_type" label="Mission Type" initialValue="waypoint">
            <Select>
              <Select.Option value="waypoint">Waypoint</Select.Option>
              <Select.Option value="mapping_2d">2D Mapping</Select.Option>
              <Select.Option value="mapping_3d">3D Mapping</Select.Option>
              <Select.Option value="linear">Linear</Select.Option>
            </Select>
          </Form.Item>
          <Space>
            <Form.Item name="auto_flight_speed" label="Speed (m/s)" initialValue={5}>
              <InputNumber min={1} max={15} />
            </Form.Item>
            <Form.Item name="takeoff_altitude" label="Takeoff Alt (m)" initialValue={50}>
              <InputNumber min={2} max={1500} />
            </Form.Item>
          </Space>
        </Form>
      </Modal>
    </div>
  );
}
