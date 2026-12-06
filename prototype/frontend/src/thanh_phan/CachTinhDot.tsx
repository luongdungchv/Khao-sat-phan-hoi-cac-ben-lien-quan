import { useEffect, useState } from "react";
import { Alert, App, Button, Card, Col, List, Row, Space, Typography } from "antd";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api, Dot, PhienBan } from "../api";
import { useBaoLoi } from "../tien_ich";
import BangThamSo from "./BangThamSo";

/** Ghi đè tham số cách tính cho riêng đợt này (mẫu phiếu giữ nguyên). */
export default function CachTinhDot({ dot, lamMoi }: { dot: Dot; lamMoi: () => void }) {
  const { message } = App.useApp();
  const baoLoi = useBaoLoi();
  const [ghiDe, setGhiDe] = useState<Record<string, string | number>>(dot.cach_tinh);
  useEffect(() => setGhiDe(dot.cach_tinh), [dot.cach_tinh]);
  const pb = useQuery({ queryKey: ["phien-ban", dot.mau_phieu.phien_ban_id],
    queryFn: () => api.get<PhienBan>(`/phien-ban-mau/${dot.mau_phieu.phien_ban_id}`) });
  const congThuc = useQuery({
    queryKey: ["cong-thuc", dot.mau_phieu.phien_ban_id, ghiDe], enabled: !!pb.data,
    queryFn: () => api.post<{ cong_thuc: string[] }>("/mau-phieu/kiem-tra",
      { dinh_nghia: { ...pb.data!.dinh_nghia, cach_tinh: { ...pb.data!.dinh_nghia.cach_tinh, ...ghiDe } } }),
  });
  const luu = useMutation({
    mutationFn: () => api.patch(`/dot/${dot.id}`, { cach_tinh: ghiDe }),
    onSuccess: () => { message.success("Đã lưu cách tính của đợt. Hãy tính lại điểm."); lamMoi(); },
    onError: baoLoi,
  });
  const khoa = dot.trang_thai === "da_duyet";

  return (
    <Row gutter={16}>
      <Col span={15}>
        <Card title="Tham số cách tính của đợt" size="small"
          extra={<Space><Button onClick={() => setGhiDe({})} disabled={khoa}>Dùng toàn bộ theo mẫu phiếu</Button>
            <Button type="primary" onClick={() => luu.mutate()} loading={luu.isPending} disabled={khoa}>Lưu</Button></Space>}>
          <Typography.Paragraph type="secondary">
            Để trống = dùng giá trị khai báo trong mẫu phiếu. Giá trị đặt ở đây chỉ áp dụng cho đợt này và được ghi vào kết quả để đối chiếu sau.
          </Typography.Paragraph>
          <BangThamSo giaTri={ghiDe} macDinh={pb.data?.dinh_nghia.cach_tinh} khoa={khoa}
            onChange={(k, v) => { const m = { ...ghiDe }; if (v === undefined || v === null) delete m[k]; else m[k] = v; setGhiDe(m); }} />
        </Card>
      </Col>
      <Col span={9}>
        <Card title="Công thức áp dụng (bằng lời)" size="small">
          {congThuc.error ? <Alert type="error" message={(congThuc.error as Error).message} /> : (
            <List size="small" dataSource={congThuc.data?.cong_thuc ?? []} renderItem={(x) => <List.Item>{x}</List.Item>} />
          )}
        </Card>
      </Col>
    </Row>
  );
}
