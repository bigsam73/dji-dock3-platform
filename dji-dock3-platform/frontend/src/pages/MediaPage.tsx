import { useEffect, useState } from "react";
import { Card, Table, Tag, Button, Image, Space } from "antd";
import { ReloadOutlined, DownloadOutlined } from "@ant-design/icons";
import { getMedia } from "../services/api";
import type { MediaFile } from "../types/device";

export default function MediaPage() {
  const [files, setFiles] = useState<MediaFile[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  const fetchMedia = async () => {
    setLoading(true);
    try {
      const res = await getMedia({ limit: 50, offset: 0 });
      setFiles(res.files);
      setTotal(res.total);
    } catch {
      // ignore
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchMedia();
  }, []);

  const columns = [
    {
      title: "Preview",
      key: "preview",
      width: 80,
      render: (_: unknown, r: MediaFile) =>
        r.thumbnail_path ? (
          <Image src={r.thumbnail_path} width={60} height={40} style={{ objectFit: "cover" }} />
        ) : (
          <div
            style={{
              width: 60,
              height: 40,
              background: "#222",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 10,
              color: "#666",
            }}
          >
            {r.media_type}
          </div>
        ),
    },
    { title: "Filename", dataIndex: "file_name", key: "name" },
    {
      title: "Type",
      dataIndex: "media_type",
      key: "type",
      render: (t: string) => (
        <Tag color={t === "photo" ? "blue" : t === "video" ? "green" : "purple"}>{t}</Tag>
      ),
    },
    {
      title: "Size",
      dataIndex: "file_size",
      key: "size",
      render: (s: number | null) => {
        if (!s) return "-";
        if (s < 1024 * 1024) return `${(s / 1024).toFixed(1)} KB`;
        return `${(s / 1024 / 1024).toFixed(1)} MB`;
      },
    },
    {
      title: "Drone",
      dataIndex: "drone_sn",
      key: "drone",
      render: (sn: string) => (sn ? <code style={{ fontSize: 11 }}>{sn}</code> : "-"),
    },
    {
      title: "Location",
      key: "location",
      render: (_: unknown, r: MediaFile) =>
        r.latitude ? `${r.latitude.toFixed(5)}, ${r.longitude?.toFixed(5)}` : "-",
    },
    {
      title: "Uploaded",
      dataIndex: "is_uploaded",
      key: "uploaded",
      render: (v: boolean) => <Tag color={v ? "success" : "warning"}>{v ? "Yes" : "No"}</Tag>,
    },
    { title: "Date", dataIndex: "created_at", key: "date" },
    {
      title: "Actions",
      key: "actions",
      render: (_: unknown, r: MediaFile) => (
        <Space>
          {r.file_path && (
            <Button
              size="small"
              icon={<DownloadOutlined />}
              href={r.file_path}
              target="_blank"
            >
              Download
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <Card
      title={`Media Files (${total})`}
      extra={
        <Button icon={<ReloadOutlined />} onClick={fetchMedia} loading={loading}>
          Refresh
        </Button>
      }
    >
      <Table dataSource={files} columns={columns} rowKey="file_id" size="small" />
    </Card>
  );
}
