import { useState } from "react";
import { Card, Select, Button, Space, Divider, Row, Col, Tag, Slider, message, Tooltip } from "antd";
import {
  UpOutlined,
  DownOutlined,
  LeftOutlined,
  RightOutlined,
  VerticalAlignTopOutlined,
  VerticalAlignBottomOutlined,
  CameraOutlined,
  VideoCameraOutlined,
  HomeOutlined,
} from "@ant-design/icons";
import { useDeviceStore } from "../stores/deviceStore";
import {
  dockControl,
  enterDRC,
  exitDRC,
  sendStick,
  controlGimbal,
  takePhoto,
} from "../services/api";

export default function ControlPage() {
  const { devices, osdMap } = useDeviceStore();
  const [dockSn, setDockSn] = useState<string>("");
  const [drcMode, setDrcMode] = useState(false);
  const [gimbalPitch, setGimbalPitch] = useState(-30);
  const [gimbalYaw, setGimbalYaw] = useState(0);

  const docks = devices.filter((d) => d.device_type === "dock" && d.status === "online");
  const selectedDock = devices.find((d) => d.sn === dockSn);
  const droneOsd = selectedDock?.child_sn ? osdMap[selectedDock.child_sn] : null;

  const send = async (fn: () => Promise<any>, label: string) => {
    try {
      await fn();
      message.success(`${label} sent`);
    } catch {
      message.error(`Failed: ${label}`);
    }
  };

  return (
    <div>
      <Card title="Dock & Drone Control">
        <Space direction="vertical" style={{ width: "100%" }} size="middle">
          <Select
            style={{ width: 350 }}
            placeholder="Select online Dock"
            value={dockSn || undefined}
            onChange={setDockSn}
          >
            {docks.map((d) => (
              <Select.Option key={d.sn} value={d.sn}>
                {d.name} ({d.sn})
              </Select.Option>
            ))}
          </Select>

          {dockSn && (
            <>
              {/* Dock Hardware Controls */}
              <Card title="Dock Hardware" size="small">
                <Space wrap>
                  <Button onClick={() => send(() => dockControl("cover/open", dockSn), "Cover Open")}>
                    Cover Open
                  </Button>
                  <Button onClick={() => send(() => dockControl("cover/close", dockSn), "Cover Close")}>
                    Cover Close
                  </Button>
                  <Divider type="vertical" />
                  <Button onClick={() => send(() => dockControl("putter/open", dockSn), "Putter Open")}>
                    Putter Open
                  </Button>
                  <Button onClick={() => send(() => dockControl("putter/close", dockSn), "Putter Close")}>
                    Putter Close
                  </Button>
                  <Divider type="vertical" />
                  <Button onClick={() => send(() => dockControl("charge/start", dockSn), "Charge Start")}>
                    Start Charge
                  </Button>
                  <Button onClick={() => send(() => dockControl("charge/stop", dockSn), "Charge Stop")}>
                    Stop Charge
                  </Button>
                  <Divider type="vertical" />
                  <Button
                    onClick={() => send(() => dockControl("light", dockSn, { enabled: true }), "Light On")}
                  >
                    Light On
                  </Button>
                  <Button
                    onClick={() => send(() => dockControl("light", dockSn, { enabled: false }), "Light Off")}
                  >
                    Light Off
                  </Button>
                  <Divider type="vertical" />
                  <Button danger onClick={() => send(() => dockControl("reboot", dockSn), "Reboot")}>
                    Reboot Dock
                  </Button>
                </Space>
              </Card>

              {/* Drone Telemetry Quick View */}
              {droneOsd && (
                <Card title="Drone Status" size="small">
                  <Space size="large" wrap>
                    <Tag color="blue">Battery: {droneOsd.battery_percent ?? "-"}%</Tag>
                    <Tag color="green">Alt: {droneOsd.altitude?.toFixed(1) ?? "-"}m</Tag>
                    <Tag color="cyan">Speed: {droneOsd.horizontal_speed?.toFixed(1) ?? "-"} m/s</Tag>
                    <Tag color="orange">Heading: {droneOsd.heading?.toFixed(0) ?? "-"} deg</Tag>
                    <Tag color={droneOsd.is_flying ? "red" : "default"}>
                      {droneOsd.is_flying ? "FLYING" : "LANDED"}
                    </Tag>
                  </Space>
                </Card>
              )}

              {/* DRC Mode Controls */}
              <Card
                title="Drone Remote Control (DRC)"
                size="small"
                extra={
                  !drcMode ? (
                    <Button
                      type="primary"
                      onClick={async () => {
                        await send(() => enterDRC(dockSn), "Enter DRC");
                        setDrcMode(true);
                      }}
                    >
                      Enter DRC Mode
                    </Button>
                  ) : (
                    <Button
                      danger
                      onClick={async () => {
                        await send(() => exitDRC(dockSn), "Exit DRC");
                        setDrcMode(false);
                      }}
                    >
                      Exit DRC Mode
                    </Button>
                  )
                }
              >
                {drcMode && (
                  <Row gutter={24}>
                    {/* Joystick Controls */}
                    <Col span={12}>
                      <div style={{ textAlign: "center" }}>
                        <div style={{ fontWeight: 600, marginBottom: 12 }}>Flight Control</div>
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, maxWidth: 180, margin: "0 auto" }}>
                          <div />
                          <Tooltip title="Forward">
                            <Button icon={<UpOutlined />} onMouseDown={() => sendStick(dockSn, 0, 0.5, 0, 0)} />
                          </Tooltip>
                          <div />
                          <Tooltip title="Left">
                            <Button icon={<LeftOutlined />} onMouseDown={() => sendStick(dockSn, -0.5, 0, 0, 0)} />
                          </Tooltip>
                          <Button onClick={() => sendStick(dockSn, 0, 0, 0, 0)}>STOP</Button>
                          <Tooltip title="Right">
                            <Button icon={<RightOutlined />} onMouseDown={() => sendStick(dockSn, 0.5, 0, 0, 0)} />
                          </Tooltip>
                          <div />
                          <Tooltip title="Backward">
                            <Button icon={<DownOutlined />} onMouseDown={() => sendStick(dockSn, 0, -0.5, 0, 0)} />
                          </Tooltip>
                          <div />
                        </div>
                        <Space style={{ marginTop: 12 }}>
                          <Tooltip title="Ascend">
                            <Button icon={<VerticalAlignTopOutlined />} onMouseDown={() => sendStick(dockSn, 0, 0, 0.5, 0)}>
                              Up
                            </Button>
                          </Tooltip>
                          <Tooltip title="Descend">
                            <Button icon={<VerticalAlignBottomOutlined />} onMouseDown={() => sendStick(dockSn, 0, 0, -0.5, 0)}>
                              Down
                            </Button>
                          </Tooltip>
                        </Space>
                      </div>
                    </Col>

                    {/* Gimbal & Camera */}
                    <Col span={12}>
                      <div style={{ fontWeight: 600, marginBottom: 12 }}>Gimbal & Camera</div>
                      <div>
                        <span>Pitch: {gimbalPitch}</span>
                        <Slider
                          min={-120}
                          max={45}
                          value={gimbalPitch}
                          onChange={setGimbalPitch}
                          onChangeComplete={(v) => controlGimbal(dockSn, v, gimbalYaw)}
                        />
                      </div>
                      <div>
                        <span>Yaw: {gimbalYaw}</span>
                        <Slider
                          min={-180}
                          max={180}
                          value={gimbalYaw}
                          onChange={setGimbalYaw}
                          onChangeComplete={(v) => controlGimbal(dockSn, gimbalPitch, v)}
                        />
                      </div>
                      <Space style={{ marginTop: 8 }}>
                        <Button
                          icon={<CameraOutlined />}
                          onClick={() => send(() => takePhoto(dockSn), "Take Photo")}
                        >
                          Photo
                        </Button>
                        <Button icon={<VideoCameraOutlined />}>Record</Button>
                        <Button
                          icon={<HomeOutlined />}
                          danger
                          onClick={() =>
                            send(
                              () =>
                                import("../services/api").then((m) =>
                                  m.dockControl("reboot", dockSn)
                                ),
                              "RTH"
                            )
                          }
                        >
                          RTH
                        </Button>
                      </Space>
                    </Col>
                  </Row>
                )}

                {!drcMode && (
                  <div style={{ color: "#888", textAlign: "center", padding: 24 }}>
                    Enter DRC mode to manually control the drone. The drone must be airborne first.
                  </div>
                )}
              </Card>
            </>
          )}

          {!dockSn && (
            <div style={{ color: "#888", textAlign: "center", padding: 48 }}>
              Select an online dock to access control features.
            </div>
          )}
        </Space>
      </Card>
    </div>
  );
}
