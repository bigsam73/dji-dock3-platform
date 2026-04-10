import { useEffect } from "react";
import { Routes, Route, Link, useLocation } from "react-router-dom";
import { Layout, Menu } from "antd";
import {
  DashboardOutlined,
  RocketOutlined,
  VideoCameraOutlined,
  PictureOutlined,
  ControlOutlined,
  ApiOutlined,
  CloudServerOutlined,
} from "@ant-design/icons";
import { wsService } from "./services/websocket";
import { useDeviceStore } from "./stores/deviceStore";
import Dashboard from "./pages/Dashboard";
import DevicesPage from "./pages/DevicesPage";
import MissionsPage from "./pages/MissionsPage";
import LivestreamPage from "./pages/LivestreamPage";
import MediaPage from "./pages/MediaPage";
import ControlPage from "./pages/ControlPage";
import ProcessingPage from "./pages/ProcessingPage";

const { Header, Sider, Content } = Layout;

export default function App() {
  const location = useLocation();
  const { handleWSMessage, fetchDevices } = useDeviceStore();

  useEffect(() => {
    // Connect WebSocket and subscribe to updates
    wsService.connect();
    const unsub = wsService.subscribe(handleWSMessage);

    // Initial data fetch
    fetchDevices();

    return () => {
      unsub();
      wsService.disconnect();
    };
  }, []);

  const menuItems = [
    { key: "/", icon: <DashboardOutlined />, label: <Link to="/">Dashboard</Link> },
    { key: "/devices", icon: <ApiOutlined />, label: <Link to="/devices">Devices</Link> },
    { key: "/missions", icon: <RocketOutlined />, label: <Link to="/missions">Missions</Link> },
    { key: "/livestream", icon: <VideoCameraOutlined />, label: <Link to="/livestream">Livestream</Link> },
    { key: "/media", icon: <PictureOutlined />, label: <Link to="/media">Media</Link> },
    { key: "/processing", icon: <CloudServerOutlined />, label: <Link to="/processing">Processing</Link> },
    { key: "/control", icon: <ControlOutlined />, label: <Link to="/control">Control</Link> },
  ];

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider breakpoint="lg" collapsedWidth="60" style={{ background: "#141414" }}>
        <div
          style={{
            height: 48,
            margin: 12,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontWeight: 700,
            fontSize: 16,
            color: "#1677ff",
            letterSpacing: 1,
          }}
        >
          DJI Dock3
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          style={{ background: "#141414" }}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: "#1a1a1a",
            padding: "0 24px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <span style={{ color: "#fff", fontSize: 18, fontWeight: 600 }}>
            DJI Dock3 Control Platform
          </span>
          <ConnectionStatus />
        </Header>
        <Content style={{ margin: 16, padding: 16, background: "#0d0d0d", borderRadius: 8 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/devices" element={<DevicesPage />} />
            <Route path="/missions" element={<MissionsPage />} />
            <Route path="/livestream" element={<LivestreamPage />} />
            <Route path="/media" element={<MediaPage />} />
            <Route path="/processing" element={<ProcessingPage />} />
            <Route path="/control" element={<ControlPage />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

function ConnectionStatus() {
  const devices = useDeviceStore((s) => s.devices);
  const online = devices.filter((d) => d.status === "online").length;
  return (
    <span style={{ color: online > 0 ? "#52c41a" : "#ff4d4f", fontSize: 13 }}>
      {online} device{online !== 1 ? "s" : ""} online
    </span>
  );
}
