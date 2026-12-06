import { useMemo, useState } from "react";
import { Card, Empty, Input, Segmented, Space, Switch, Table, Tag, Typography } from "antd";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, Dot, YKien } from "../api";
import { useBaoLoi } from "../tien_ich";

/** Kiểm duyệt ý kiến: tìm kiếm, ẩn ý kiến không phù hợp trước khi in PDF. */
export default function YKienDot({ dot }: { dot: Dot }) {
  const qc = useQueryClient();
  const baoLoi = useBaoLoi();
  const [tim, setTim] = useState("");
  const [loc, setLoc] = useState("tat_ca");
  const q = useQuery({ queryKey: ["y-kien", dot.id], queryFn: () => api.get<YKien[]>(`/dot/${dot.id}/y-kien`),
    enabled: !!dot.ngay_tinh });
  const sua = useMutation({
    mutationFn: (b: { id: number; an: boolean }) => api.patch(`/y-kien/${b.id}`, { an: b.an }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["y-kien", dot.id] }),
    onError: baoLoi,
  });
  const ds = useMemo(() => (q.data ?? []).filter((y) =>
    (loc === "tat_ca" || (loc === "an" ? y.an : !y.an)) &&
    (!tim || `${y.ca_nhan} ${y.don_vi} ${y.noi_dung}`.toLowerCase().includes(tim.toLowerCase()))), [q.data, tim, loc]);
  const cotKem = Object.keys(q.data?.[0]?.kem ?? {});
  const nhieuCau = new Set((q.data ?? []).map((y) => y.cau_hoi)).size > 1;

  if (!dot.ngay_tinh) return <Card><Empty description="Tính điểm trước để xem ý kiến" /></Card>;
  return (
    <Card>
      <Space style={{ marginBottom: 12 }} wrap>
        <Input.Search placeholder="Tìm theo tên, đơn vị, nội dung" allowClear style={{ width: 320 }} onChange={(e) => setTim(e.target.value)} />
        <Segmented value={loc} onChange={(v) => setLoc(String(v))} options={[
          { value: "tat_ca", label: `Tất cả (${q.data?.length ?? 0})` },
          { value: "hien", label: "Đang hiện" },
          { value: "an", label: `Đã ẩn (${(q.data ?? []).filter((y) => y.an).length})` },
        ]} />
        <Typography.Text type="secondary">Ý kiến bị ẩn không được in vào PDF. Ý kiến vô nghĩa (“không”, “ok”…) đã được lọc sẵn theo cấu hình mẫu phiếu.</Typography.Text>
      </Space>
      <Table<YKien> size="small" rowKey="id" loading={q.isLoading} dataSource={ds} pagination={{ pageSize: 20 }}
        rowClassName={(y) => (y.an ? "y-kien-an" : "")}
        columns={[
          ...(dot.so_nguoi !== null && ds.some((y) => y.don_vi) ? [{ title: "Đơn vị", dataIndex: "don_vi", width: 120 }] : []),
          { title: "Người được đánh giá", dataIndex: "ca_nhan", width: 180 },
          ...cotKem.map((c) => ({ title: c, width: 120, render: (_: unknown, y: YKien) => y.kem[c] })),
          ...(nhieuCau ? [{ title: "Câu hỏi", dataIndex: "cau_hoi", width: 180 }] : []),
          { title: "Ý kiến", dataIndex: "noi_dung", render: (v: string, y: YKien) => y.an ? <Typography.Text delete type="secondary">{v}</Typography.Text> : v },
          { title: "Ẩn", width: 80, render: (_: unknown, y: YKien) => (
            <Switch size="small" checked={y.an} disabled={dot.trang_thai === "da_duyet"}
              onChange={(an) => sua.mutate({ id: y.id, an })} />
          ) },
          { title: "", width: 70, render: (_: unknown, y: YKien) => y.an ? <Tag>đã ẩn</Tag> : null },
        ]} />
    </Card>
  );
}
