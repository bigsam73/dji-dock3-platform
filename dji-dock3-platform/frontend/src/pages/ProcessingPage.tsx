import { useEffect, useState, useRef } from "react";
import {
  Card,
  Table,
  Tag,
  Button,
  Space,
  Modal,
  Form,
  Input,
  Select,
  Progress,
  Descriptions,
  Badge,
  Tabs,
  Typography,
  Tooltip,
  message,
  Popconfirm,
} from "antd";
import {
  ReloadOutlined,
  PlusOutlined,
  PlayCircleOutlined,
  StopOutlined,
  DeleteOutlined,
  DownloadOutlined,
  CloudServerOutlined,
  EyeOutlined,
  RedoOutlined,
  FileTextOutlined,
} from "@ant-design/icons";
import {
  getWebODMStatus,
  getProcessingTasks,
  createProcessingTask,
  cancelProcessingTask,
  retryProcessingTask,
  deleteProcessingTask,
  getProcessingLogs,
  getAssetDownloadUrl,
  getMissions,
  getMedia,
} from "../services/api";
import { wsService } from "../services/websocket";
import type { ProcessingTask, WebODMStatus, Mission, MediaFile } from "../types/device";

const { Text } = Typography;
const { TabPane } = Tabs;

const STATUS_COLORS: Record<string, string> = {
  pending: "default",
  downloading: "processing",
  uploading: "processing",
  queued: "warning",
  processing: "processing",
  completed: "success",
  failed: "error",
  cancelled: "default",
};

const STATUS_LABELS: Record<string, string> = {
  pending: "Pending",
  downloading: "Downloading Images",
  uploading: "Uploading to WebODM",
  queued: "Queued",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
};

export default function ProcessingPage() {
  const [tasks, setTasks] = useState<ProcessingTask[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [webodmStatus, setWebodmStatus] = useState<WebODMStatus | null>(null);

  // Create task modal
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm] = Form.useForm();
  const [missions, setMissions] = useState<Mission[]>([]);
  const [mediaFiles, setMediaFiles] = useState<MediaFile[]>([]);
  const [createMode, setCreateMode] = useState<"mission" | "files">("mission");
  const [creating, setCreating] = useState(false);

  // Detail modal
  const [detailOpen, setDetailOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<ProcessingTask | null>(null);

  // Logs modal
  const [logsOpen, setLogsOpen] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [logTaskId, setLogTaskId] = useState<string>("");
  const logIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const res = await getProcessingTasks({ limit: 50 });
      setTasks(res.tasks);
      setTotal(res.total);
    } catch {
      // ignore
    }
    setLoading(false);
  };

  const fetchStatus = async () => {
    try {
      const status = await getWebODMStatus();
      setWebodmStatus(status);
    } catch {
      setWebodmStatus({ connected: false, url: "", version: null, processing_nodes: 0, active_tasks: 0 });
    }
  };

  useEffect(() => {
    fetchTasks();
    fetchStatus();

    // Subscribe to WebSocket for real-time progress updates
    const unsub = wsService.subscribe((msg) => {
      if (msg.type === "event") {
        const data = msg.data as { method?: string; payload?: Record<string, unknown> };
        if (data.method === "webodm_progress") {
          const payload = data.payload as {
            task_id: string;
            status: string;
            progress: number;
            error?: string;
            assets?: string[];
          };
          setTasks((prev) =>
            prev.map((t) =>
              t.task_id === payload.task_id
                ? {
                    ...t,
                    status: payload.status as ProcessingTask["status"],
                    progress: payload.progress,
                    last_error: payload.error || t.last_error,
                    available_assets: payload.assets || t.available_assets,
                  }
                : t
            )
          );
        }
      }
    });

    // Poll tasks periodically for active ones
    const pollInterval = setInterval(() => {
      fetchTasks();
    }, 15000);

    return () => {
      unsub();
      clearInterval(pollInterval);
    };
  }, []);

  const handleCreate = async () => {
    try {
      const values = await createForm.validateFields();
      setCreating(true);
      await createProcessingTask({
        name: values.name,
        mission_id: createMode === "mission" ? values.mission_id : undefined,
        file_ids: createMode === "files" ? values.file_ids : undefined,
        options: [],
      });
      message.success("Processing task created");
      setCreateOpen(false);
      createForm.resetFields();
      fetchTasks();
    } catch (err: unknown) {
      if (err && typeof err === "object" && "response" in err) {
        const axiosErr = err as { response?: { data?: { detail?: string } } };
        message.error(axiosErr.response?.data?.detail || "Failed to create task");
      }
    } finally {
      setCreating(false);
    }
  };

  const handleCancel = async (taskId: string) => {
    try {
      await cancelProcessingTask(taskId);
      message.success("Task cancelled");
      fetchTasks();
    } catch {
      message.error("Failed to cancel task");
    }
  };

  const handleRetry = async (taskId: string) => {
    try {
      await retryProcessingTask(taskId);
      message.success("Task restarted");
      fetchTasks();
    } catch {
      message.error("Failed to retry task");
    }
  };

  const handleDelete = async (taskId: string) => {
    try {
      await deleteProcessingTask(taskId);
      message.success("Task deleted");
      fetchTasks();
    } catch {
      message.error("Failed to delete task");
    }
  };

  const openCreateModal = async () => {
    setCreateOpen(true);
    try {
      const [missionsRes, mediaRes] = await Promise.all([
        getMissions(),
        getMedia({ limit: 200 }),
      ]);
      setMissions(missionsRes.missions);
      setMediaFiles(mediaRes.files.filter((f) => f.media_type === "photo"));
    } catch {
      // ignore
    }
  };

  const showDetail = (task: ProcessingTask) => {
    setSelectedTask(task);
    setDetailOpen(true);
  };

  const showLogs = async (taskId: string) => {
    setLogTaskId(taskId);
    setLogs([]);
    setLogsOpen(true);

    const fetchLogs = async () => {
      try {
        const res = await getProcessingLogs(taskId, 0);
        setLogs(res.lines);
      } catch {
        // ignore
      }
    };

    await fetchLogs();
    logIntervalRef.current = setInterval(fetchLogs, 5000);
  };

  const closeLogs = () => {
    setLogsOpen(false);
    if (logIntervalRef.current) {
      clearInterval(logIntervalRef.current);
      logIntervalRef.current = null;
    }
  };

  const formatDuration = (ms: number | null) => {
    if (!ms) return "-";
    const seconds = Math.floor(ms / 1000);
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    if (m > 60) {
      const h = Math.floor(m / 60);
      return `${h}h ${m % 60}m ${s}s`;
    }
    return `${m}m ${s}s`;
  };

  const isActive = (status: string) =>
    ["pending", "downloading", "uploading", "queued", "processing"].includes(status);

  const columns = [
    {
      title: "Name",
      dataIndex: "name",
      key: "name",
      render: (name: string, r: ProcessingTask) => (
        <Space direction="vertical" size={0}>
          <Text strong style={{ fontSize: 13 }}>{name}</Text>
          {r.auto_triggered && (
            <Tag color="blue" style={{ fontSize: 10 }}>AUTO</Tag>
          )}
        </Space>
      ),
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 160,
      render: (status: string, r: ProcessingTask) => (
        <Space direction="vertical" size={2} style={{ width: "100%" }}>
          <Badge
            status={STATUS_COLORS[status] as "default" | "processing" | "success" | "error" | "warning"}
            text={STATUS_LABELS[status] || status}
          />
          {isActive(status) && (
            <Progress
              percent={Math.round(r.progress)}
              size="small"
              status={status === "failed" ? "exception" : "active"}
              style={{ width: 120 }}
            />
          )}
        </Space>
      ),
    },
    {
      title: "Images",
      key: "images",
      width: 100,
      render: (_: unknown, r: ProcessingTask) => (
        <Text style={{ fontSize: 12 }}>
          {r.images_uploaded}/{r.image_count}
        </Text>
      ),
    },
    {
      title: "Mission",
      dataIndex: "mission_id",
      key: "mission",
      width: 130,
      render: (id: string | null) =>
        id ? <code style={{ fontSize: 10 }}>{id.slice(0, 12)}...</code> : "-",
    },
    {
      title: "Duration",
      dataIndex: "processing_time_ms",
      key: "duration",
      width: 100,
      render: (ms: number | null) => formatDuration(ms),
    },
    {
      title: "Date",
      dataIndex: "created_at",
      key: "date",
      width: 140,
      render: (d: string | null) =>
        d ? new Date(d).toLocaleString("ko-KR", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "-",
    },
    {
      title: "Actions",
      key: "actions",
      width: 260,
      render: (_: unknown, r: ProcessingTask) => (
        <Space size={4}>
          <Tooltip title="Details">
            <Button size="small" icon={<EyeOutlined />} onClick={() => showDetail(r)} />
          </Tooltip>
          <Tooltip title="Logs">
            <Button size="small" icon={<FileTextOutlined />} onClick={() => showLogs(r.task_id)} />
          </Tooltip>
          {isActive(r.status) && (
            <Tooltip title="Cancel">
              <Button size="small" danger icon={<StopOutlined />} onClick={() => handleCancel(r.task_id)} />
            </Tooltip>
          )}
          {(r.status === "failed" || r.status === "cancelled") && (
            <Tooltip title="Retry">
              <Button size="small" icon={<RedoOutlined />} onClick={() => handleRetry(r.task_id)} />
            </Tooltip>
          )}
          {r.status === "completed" && r.available_assets && (
            <Tooltip title="Download All">
              <Button
                size="small"
                type="primary"
                icon={<DownloadOutlined />}
                href={getAssetDownloadUrl(r.task_id, "all.zip")}
                target="_blank"
              />
            </Tooltip>
          )}
          {!isActive(r.status) && (
            <Popconfirm title="Delete this task?" onConfirm={() => handleDelete(r.task_id)}>
              <Button size="small" danger icon={<DeleteOutlined />} />
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  const activeCount = tasks.filter((t) => isActive(t.status)).length;
  const completedCount = tasks.filter((t) => t.status === "completed").length;

  return (
    <div>
      {/* WebODM Status Bar */}
      <Card size="small" style={{ marginBottom: 12 }}>
        <Space size={24}>
          <Space>
            <CloudServerOutlined style={{ fontSize: 18 }} />
            <Text strong>WebODM Server</Text>
            {webodmStatus ? (
              <Tag color={webodmStatus.connected ? "success" : "error"}>
                {webodmStatus.connected ? "Connected" : "Disconnected"}
              </Tag>
            ) : (
              <Tag>Checking...</Tag>
            )}
          </Space>
          {webodmStatus?.connected && (
            <>
              <Text type="secondary" style={{ fontSize: 12 }}>
                URL: {webodmStatus.url}
              </Text>
              <Text type="secondary" style={{ fontSize: 12 }}>
                Nodes: {webodmStatus.processing_nodes}
              </Text>
            </>
          )}
          <Space>
            <Tag color="blue">{activeCount} Active</Tag>
            <Tag color="green">{completedCount} Completed</Tag>
          </Space>
        </Space>
      </Card>

      {/* Task List */}
      <Card
        title={`Processing Tasks (${total})`}
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={fetchTasks} loading={loading}>
              Refresh
            </Button>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={openCreateModal}
              disabled={!webodmStatus?.connected}
            >
              New Task
            </Button>
          </Space>
        }
      >
        <Table
          dataSource={tasks}
          columns={columns}
          rowKey="task_id"
          size="small"
          pagination={{ pageSize: 20 }}
        />
      </Card>

      {/* Create Task Modal */}
      <Modal
        title="Create Processing Task"
        open={createOpen}
        onOk={handleCreate}
        onCancel={() => setCreateOpen(false)}
        confirmLoading={creating}
        width={600}
        okText="Start Processing"
        okButtonProps={{ icon: <PlayCircleOutlined /> }}
      >
        <Form form={createForm} layout="vertical">
          <Form.Item name="name" label="Task Name" rules={[{ required: true }]}>
            <Input placeholder="e.g. Site A Orthophoto Processing" />
          </Form.Item>

          <Tabs
            activeKey={createMode}
            onChange={(k) => setCreateMode(k as "mission" | "files")}
            size="small"
          >
            <TabPane tab="From Mission" key="mission">
              <Form.Item
                name="mission_id"
                label="Select Mission"
                rules={createMode === "mission" ? [{ required: true, message: "Select a mission" }] : []}
              >
                <Select
                  placeholder="Choose a completed mission"
                  showSearch
                  optionFilterProp="children"
                  options={missions
                    .filter((m) => m.status === "completed")
                    .map((m) => ({
                      value: m.mission_id,
                      label: `${m.name} (${m.mission_type}) - ${m.dock_sn?.slice(0, 10)}`,
                    }))}
                />
              </Form.Item>
            </TabPane>
            <TabPane tab="Select Files" key="files">
              <Form.Item
                name="file_ids"
                label="Select Photos"
                rules={createMode === "files" ? [{ required: true, message: "Select at least 2 photos" }] : []}
              >
                <Select
                  mode="multiple"
                  placeholder="Choose photos to process"
                  showSearch
                  optionFilterProp="children"
                  maxTagCount={5}
                  options={mediaFiles.map((f) => ({
                    value: f.file_id,
                    label: `${f.file_name} (${f.drone_sn || "unknown"})`,
                  }))}
                />
              </Form.Item>
            </TabPane>
          </Tabs>
        </Form>
      </Modal>

      {/* Task Detail Modal */}
      <Modal
        title="Task Details"
        open={detailOpen}
        onCancel={() => setDetailOpen(false)}
        footer={null}
        width={700}
      >
        {selectedTask && (
          <div>
            <Descriptions bordered column={2} size="small">
              <Descriptions.Item label="Task ID" span={2}>
                <code style={{ fontSize: 11 }}>{selectedTask.task_id}</code>
              </Descriptions.Item>
              <Descriptions.Item label="Name">{selectedTask.name}</Descriptions.Item>
              <Descriptions.Item label="Status">
                <Badge
                  status={STATUS_COLORS[selectedTask.status] as "default" | "processing" | "success" | "error" | "warning"}
                  text={STATUS_LABELS[selectedTask.status]}
                />
              </Descriptions.Item>
              <Descriptions.Item label="Progress">
                <Progress percent={Math.round(selectedTask.progress)} size="small" />
              </Descriptions.Item>
              <Descriptions.Item label="Images">
                {selectedTask.images_uploaded}/{selectedTask.image_count}
              </Descriptions.Item>
              <Descriptions.Item label="Mission ID">
                {selectedTask.mission_id || "-"}
              </Descriptions.Item>
              <Descriptions.Item label="Auto Triggered">
                {selectedTask.auto_triggered ? "Yes" : "No"}
              </Descriptions.Item>
              <Descriptions.Item label="Drone SN">
                {selectedTask.drone_sn || "-"}
              </Descriptions.Item>
              <Descriptions.Item label="Duration">
                {formatDuration(selectedTask.processing_time_ms)}
              </Descriptions.Item>
              {selectedTask.webodm_project_id && (
                <Descriptions.Item label="WebODM Project">
                  #{selectedTask.webodm_project_id}
                </Descriptions.Item>
              )}
              {selectedTask.webodm_task_id && (
                <Descriptions.Item label="WebODM Task">
                  <code style={{ fontSize: 10 }}>{selectedTask.webodm_task_id}</code>
                </Descriptions.Item>
              )}
              {selectedTask.last_error && (
                <Descriptions.Item label="Error" span={2}>
                  <Text type="danger" style={{ fontSize: 12 }}>{selectedTask.last_error}</Text>
                </Descriptions.Item>
              )}
              <Descriptions.Item label="Created">{selectedTask.created_at}</Descriptions.Item>
              <Descriptions.Item label="Updated">{selectedTask.updated_at}</Descriptions.Item>
            </Descriptions>

            {/* Download assets if completed */}
            {selectedTask.status === "completed" && selectedTask.available_assets && (
              <Card title="Download Results" size="small" style={{ marginTop: 16 }}>
                <Space wrap>
                  {selectedTask.available_assets.map((asset) => (
                    <Button
                      key={asset}
                      icon={<DownloadOutlined />}
                      size="small"
                      href={getAssetDownloadUrl(selectedTask.task_id, asset)}
                      target="_blank"
                    >
                      {asset}
                    </Button>
                  ))}
                </Space>
              </Card>
            )}
          </div>
        )}
      </Modal>

      {/* Logs Modal */}
      <Modal
        title={`Processing Logs - ${logTaskId.slice(0, 12)}`}
        open={logsOpen}
        onCancel={closeLogs}
        footer={null}
        width={800}
      >
        <div
          style={{
            background: "#0a0a0a",
            border: "1px solid #333",
            borderRadius: 4,
            padding: 12,
            maxHeight: 500,
            overflowY: "auto",
            fontFamily: "monospace",
            fontSize: 11,
            lineHeight: 1.6,
            whiteSpace: "pre-wrap",
          }}
        >
          {logs.length > 0 ? (
            logs.map((line, idx) => (
              <div key={idx} style={{ color: line.includes("ERROR") ? "#ff4d4f" : line.includes("WARN") ? "#faad14" : "#d9d9d9" }}>
                {line}
              </div>
            ))
          ) : (
            <Text type="secondary">No logs available yet...</Text>
          )}
        </div>
      </Modal>
    </div>
  );
}
