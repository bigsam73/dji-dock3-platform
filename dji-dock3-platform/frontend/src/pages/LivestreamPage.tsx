import { useState } from "react";
import { Card, Select, Button, Space, Input, Radio, Tag, message } from "antd";
import { VideoCameraOutlined, StopOutlined } from "@ant-design/icons";
import { useDeviceStore } from "../stores/deviceStore";
import { startLivestream, stopLivestream } from "../services/api";

export default function LivestreamPage() {
  const { devices } = useDeviceStore();
  const [dockSn, setDockSn] = useState<string>("");
  const [droneSn, setDroneSn] = useState<string>("");
  const [videoId, setVideoId] = useState("normal-0");
  const [urlType, setUrlType] = useState(1);
  const [streamUrl, setStreamUrl] = useState("");
  const [streaming, setStreaming] = useState(false);

  const docks = devices.filter((d) => d.device_type === "dock");

  const handleDockSelect = (sn: string) => {
    setDockSn(sn);
    const dock = devices.find((d) => d.sn === sn);
    if (dock?.child_sn) setDroneSn(dock.child_sn);
  };

  const handleStart = async () => {
    if (!dockSn || !droneSn) {
      message.warning("Select a dock first");
      return;
    }
    if (urlType === 1 && !streamUrl) {
      message.warning("Enter RTMP URL");
      return;
    }
    try {
      await startLivestream({
        dock_sn: dockSn,
        drone_sn: droneSn,
        video_id: videoId,
        url_type: urlType,
        url: streamUrl || undefined,
      });
      setStreaming(true);
      message.success("Livestream start command sent");
    } catch {
      message.error("Failed to start livestream");
    }
  };

  const handleStop = async () => {
    try {
      await stopLivestream({ dock_sn: dockSn, drone_sn: droneSn, video_id: videoId });
      setStreaming(false);
      message.success("Livestream stopped");
    } catch {
      message.error("Failed to stop livestream");
    }
  };

  return (
    <div>
      <Card title="Live Video Streaming">
        <Space direction="vertical" style={{ width: "100%" }} size="middle">
          <Space wrap>
            <Select
              style={{ width: 300 }}
              placeholder="Select Dock"
              value={dockSn || undefined}
              onChange={handleDockSelect}
            >
              {docks.map((d) => (
                <Select.Option key={d.sn} value={d.sn}>
                  {d.name} ({d.sn})
                </Select.Option>
              ))}
            </Select>

            {droneSn && (
              <Tag color="green">Drone: {droneSn}</Tag>
            )}
          </Space>

          <Space wrap>
            <span>Camera:</span>
            <Radio.Group value={videoId} onChange={(e) => setVideoId(e.target.value)}>
              <Radio.Button value="normal-0">Normal</Radio.Button>
              <Radio.Button value="wide-0">Wide</Radio.Button>
              <Radio.Button value="zoom-0">Zoom</Radio.Button>
              <Radio.Button value="ir-0">IR/Thermal</Radio.Button>
            </Radio.Group>
          </Space>

          <Space wrap>
            <span>Protocol:</span>
            <Radio.Group value={urlType} onChange={(e) => setUrlType(e.target.value)}>
              <Radio.Button value={1}>RTMP</Radio.Button>
              <Radio.Button value={2}>RTSP</Radio.Button>
              <Radio.Button value={0}>Agora</Radio.Button>
              <Radio.Button value={3}>GB28181</Radio.Button>
            </Radio.Group>
          </Space>

          {(urlType === 1 || urlType === 2) && (
            <Input
              placeholder={urlType === 1 ? "rtmp://server/live/stream_key" : "rtsp://server/stream"}
              value={streamUrl}
              onChange={(e) => setStreamUrl(e.target.value)}
              style={{ maxWidth: 500 }}
            />
          )}

          <Space>
            <Button
              type="primary"
              icon={<VideoCameraOutlined />}
              onClick={handleStart}
              disabled={streaming}
            >
              Start Stream
            </Button>
            <Button
              danger
              icon={<StopOutlined />}
              onClick={handleStop}
              disabled={!streaming}
            >
              Stop Stream
            </Button>
          </Space>

          {streaming && (
            <Card
              style={{
                marginTop: 16,
                background: "#000",
                height: 400,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <div style={{ color: "#666", textAlign: "center" }}>
                <VideoCameraOutlined style={{ fontSize: 48, marginBottom: 12 }} />
                <div>Stream is active. Connect your video player to the stream URL.</div>
                {streamUrl && (
                  <code style={{ color: "#1677ff", marginTop: 8, display: "block" }}>
                    {streamUrl}
                  </code>
                )}
                <div style={{ marginTop: 8, color: "#888", fontSize: 12 }}>
                  Use VLC, ffplay, or embed an RTMP/RTSP player to view the stream.
                </div>
              </div>
            </Card>
          )}
        </Space>
      </Card>
    </div>
  );
}
