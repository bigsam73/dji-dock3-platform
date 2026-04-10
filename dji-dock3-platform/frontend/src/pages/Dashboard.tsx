import { useEffect } from "react";
import { Card, Col, Row, Statistic, Tag, Table, Progress } from "antd";
import {
  ApiOutlined,
  RocketOutlined,
  ThunderboltOutlined,
  CloudOutlined,
} from "@ant-design/icons";
import { useDeviceStore } from "../stores/deviceStore";

export default function Dashboard() {
  const { devices, osdMap, missions, fetchDevices, fetchMissions } = useDeviceStore();

  useEffect(() => {
    fetchDevices();
    fetchMissions();
  }, []);

  const onlineDevices = devices.filter((d) => d.status === "online");
  const docks = devices.filter((d) => d.device_type === "dock");
  const drones = devices.filter((d) => d.device_type === "drone");
  const activeMissions = missions.filter((m) => m.status === "executing");

  const deviceColumns = [
    {
      title: "Name",
      dataIndex: "name",
      key: "name",
    },
    {
      title: "SN",
      dataIndex: "sn",
      key: "sn",
      render: (sn: string) => <code style={{ fontSize: 12 }}>{sn}</code>,
    },
    {
      title: "Type",
      dataIndex: "device_type",
      key: "device_type",
      render: (type: string) => (
        <Tag color={type === "dock" ? "blue" : "green"}>{type.toUpperCase()}</Tag>
      ),
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      render: (status: string) => (
        <Tag color={status === "online" ? "success" : "default"}>{status}</Tag>
      ),
    },
    {
      title: "Battery",
      key: "battery",
      render: (_: unknown, record: { sn: string }) => {
        const osd = osdMap[record.sn];
        if (!osd?.battery_percent) return "-";
        return (
          <Progress
            percent={osd.battery_percent}
            size="small"
            status={osd.battery_percent < 20 ? "exception" : "normal"}
            style={{ width: 100 }}
          />
        );
      },
    },
    {
      title: "Position",
      key: "position",
      render: (_: unknown, record: { sn: string }) => {
        const osd = osdMap[record.sn];
        if (!osd?.latitude) return "-";
        return `${osd.latitude.toFixed(6)}, ${osd.longitude?.toFixed(6)}`;
      },
    },
  ];

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Total Devices"
              value={devices.length}
              prefix={<ApiOutlined />}
              valueStyle={{ color: "#1677ff" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Online Devices"
              value={onlineDevices.length}
              prefix={<ThunderboltOutlined />}
              valueStyle={{ color: "#52c41a" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Docks / Drones"
              value={`${docks.length} / ${drones.length}`}
              prefix={<CloudOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Active Missions"
              value={activeMissions.length}
              prefix={<RocketOutlined />}
              valueStyle={{ color: activeMissions.length > 0 ? "#faad14" : undefined }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="Devices" style={{ marginTop: 16 }}>
        <Table
          dataSource={devices}
          columns={deviceColumns}
          rowKey="sn"
          size="small"
          pagination={false}
        />
      </Card>

      {activeMissions.length > 0 && (
        <Card title="Active Missions" style={{ marginTop: 16 }}>
          {activeMissions.map((m) => (
            <Card.Grid key={m.mission_id} style={{ width: "50%" }}>
              <div style={{ fontWeight: 600 }}>{m.name}</div>
              <div style={{ fontSize: 12, color: "#888" }}>Dock: {m.dock_sn}</div>
              <Progress percent={m.progress} status="active" />
            </Card.Grid>
          ))}
        </Card>
      )}
    </div>
  );
}
