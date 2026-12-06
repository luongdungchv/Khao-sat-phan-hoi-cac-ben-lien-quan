import { Breadcrumb, Button, Card, Descriptions, Input, Modal, Space, Spin, Tabs, Tag, Typography } from "antd";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useState } from "react";
import { api, Dot } from "../api";
import { vi } from "../ngon_ngu/vi";
import { lamTron, ngay, useBaoLoi } from "../tien_ich";
import NhapDuLieu from "../thanh_phan/NhapDuLieu";
import KetQuaDot from "../thanh_phan/KetQuaDot";
import YKienDot from "../thanh_phan/YKienDot";
import BaoCaoDot from "../thanh_phan/BaoCaoDot";
import CachTinhDot from "../thanh_phan/CachTinhDot";

export default function ChiTietDot() {
  const { id } = useParams();
  const dotId = Number(id);
  const nav = useNavigate();
  const qc = useQueryClient();
  const baoLoi = useBaoLoi();
  const [lyDo, setLyDo] = useState("");
  const [moBoDuyet, setMoBoDuyet] = useState(false);
  const [thamSo, setThamSo] = useSearchParams();
  const q = useQuery({ queryKey: ["dot", dotId], queryFn: () => api.get<Dot>(`/dot/${dotId}`) });

  const lamMoi = () => {
    qc.invalidateQueries({ queryKey: ["dot"] });
    qc.invalidateQueries({ queryKey: ["ket-qua", dotId] });
    qc.invalidateQueries({ queryKey: ["y-kien", dotId] });
  };
  const duyet = useMutation({
    mutationFn: (b: { duyet: boolean; ly_do: string }) => api.post(`/dot/${dotId}/duyet`, b),
    onSuccess: () => { setMoBoDuyet(false); setLyDo(""); lamMoi(); },
    onError: baoLoi,
  });
  const xoa = useMutation({
    mutationFn: () => api.del(`/dot/${dotId}`),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["dot"] }); nav("/dot"); },
    onError: baoLoi,
  });

  if (q.isLoading || !q.data) return <Spin />;
  const d = q.data;
  const daDuyet = d.trang_thai === "da_duyet";

  return (
    <>
      <Breadcrumb items={[{ title: <Link to="/dot">Đợt khảo sát</Link> }, { title: d.ten }]} style={{ marginBottom: 12 }} />
      <Card style={{ marginBottom: 16 }}>
        <Space style={{ width: "100%", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <Typography.Title level={4} style={{ marginTop: 0 }}>
              {d.ten} <Tag color={vi.mauTrangThaiDot[d.trang_thai]}>{d.nhan_trang_thai}</Tag>
            </Typography.Title>
            <Descriptions size="small" column={4} items={[
              { label: "Mẫu phiếu", children: <Link to={`/mau-phieu/${d.mau_phieu.id}`}>{d.mau_phieu.ma} (phiên bản {d.mau_phieu.phien_ban})</Link> },
              { label: "Năm học", children: d.nam_hoc },
              { label: "Học kỳ", children: d.hoc_ky || "Cả năm" },
              { label: "Tính lần cuối", children: ngay(d.ngay_tinh) || "Chưa tính" },
              { label: "Số người", children: d.so_nguoi ?? "–" },
              { label: "TBC toàn trường", children: lamTron(d.tbc_truong, 2) || "–" },
              { label: "Số tệp dữ liệu", children: d.tep?.length ?? 0 },
            ]} />
          </div>
          <Space>
            {d.trang_thai === "da_tinh" && (
              <Button type="primary" onClick={() => duyet.mutate({ duyet: true, ly_do: "" })}>Duyệt số liệu</Button>
            )}
            {daDuyet && <Button onClick={() => setMoBoDuyet(true)}>Bỏ duyệt</Button>}
            <Button danger disabled={daDuyet} onClick={() => Modal.confirm({
              title: "Xóa đợt này?", content: "Toàn bộ tệp dữ liệu, kết quả và các lần xuất PDF của đợt sẽ bị xóa.",
              okText: "Xóa", okButtonProps: { danger: true }, onOk: () => xoa.mutateAsync(),
            })}>Xóa đợt</Button>
          </Space>
        </Space>
      </Card>
      <Tabs
        type="card"
        activeKey={thamSo.get("tab") ?? "du-lieu"}
        onChange={(k) => setThamSo({ tab: k }, { replace: true })}
        items={[
          { key: "du-lieu", label: "1. Dữ liệu", children: <NhapDuLieu dot={d} lamMoi={lamMoi} /> },
          { key: "cach-tinh", label: "2. Cách tính", children: <CachTinhDot dot={d} lamMoi={lamMoi} /> },
          { key: "ket-qua", label: "3. Kết quả", children: <KetQuaDot dot={d} lamMoi={lamMoi} /> },
          { key: "y-kien", label: "4. Ý kiến", children: <YKienDot dot={d} /> },
          { key: "bao-cao", label: "5. Báo cáo PDF", children: <BaoCaoDot dot={d} lamMoi={lamMoi} /> },
        ]}
      />
      <Modal title="Bỏ duyệt đợt" open={moBoDuyet} onCancel={() => setMoBoDuyet(false)} okText="Bỏ duyệt"
        onOk={() => duyet.mutate({ duyet: false, ly_do: lyDo })} okButtonProps={{ disabled: !lyDo.trim() }}>
        <Typography.Paragraph>Số liệu sẽ được mở khóa để sửa hoặc tính lại. Lý do được ghi vào nhật ký.</Typography.Paragraph>
        <Input.TextArea rows={3} value={lyDo} onChange={(e) => setLyDo(e.target.value)} placeholder="Lý do (bắt buộc)" />
      </Modal>
    </>
  );
}
