import { useState } from "react";
import { App, Button, Card, Input, Modal, Space, Table, Tag, Typography, Upload } from "antd";
import { UploadOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, TepDinhKem, url } from "../api";
import { ngay, useBaoLoi } from "../tien_ich";

export default function ThuVienDinhKem() {
  const qc = useQueryClient();
  const { message } = App.useApp();
  const baoLoi = useBaoLoi();
  const [nhan, setNhan] = useState("");
  const [xem, setXem] = useState<TepDinhKem | null>(null);
  const q = useQuery({ queryKey: ["tep-dinh-kem"], queryFn: () => api.get<TepDinhKem[]>("/tep-dinh-kem") });
  const xoa = useMutation({ mutationFn: (id: number) => api.del(`/tep-dinh-kem/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tep-dinh-kem"] }), onError: baoLoi });

  return (
    <>
      <Typography.Title level={3}>Tệp đính kèm</Typography.Title>
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <Input style={{ width: 320 }} placeholder="Nhãn tệp (ví dụ: Phiếu khảo sát giấy 2025)" value={nhan} onChange={(e) => setNhan(e.target.value)} />
          <Upload accept=".pdf,.png,.jpg,.jpeg" showUploadList={false} customRequest={async ({ file, onSuccess, onError }) => {
            const fd = new FormData();
            fd.append("tep", file as Blob);
            fd.append("nhan", nhan);
            try {
              const r = await api.form<TepDinhKem>("/tep-dinh-kem", fd);
              message.success(`Đã thêm “${r.nhan}”.`);
              setNhan("");
              qc.invalidateQueries({ queryKey: ["tep-dinh-kem"] });
              onSuccess?.(r);
            } catch (e) { baoLoi(e); onError?.(e as Error); }
          }}>
            <Button type="primary" icon={<UploadOutlined />}>Tải lên PDF hoặc ảnh</Button>
          </Upload>
          <Typography.Text type="secondary">Tệp được chép vào thư mục dữ liệu của phần mềm. Chọn tệp đính kèm cho từng đợt ở tab “Báo cáo PDF”.</Typography.Text>
        </Space>
      </Card>
      <Card>
        <Table<TepDinhKem> rowKey="id" loading={q.isLoading} dataSource={q.data} columns={[
          { title: "Nhãn", dataIndex: "nhan" },
          { title: "Tệp gốc", dataIndex: "ten_goc" },
          { title: "Loại", dataIndex: "loai", render: (v) => <Tag>{v === "anh" ? "Ảnh" : "PDF"}</Tag> },
          { title: "Số trang", dataIndex: "so_trang", align: "right" },
          { title: "Ngày tải", dataIndex: "ngay_tai", render: ngay },
          { title: "", render: (_, t) => (
            <Space>
              <Button size="small" onClick={() => setXem(t)}>Xem</Button>
              <Button size="small" danger onClick={() => Modal.confirm({ title: `Xóa “${t.nhan}”?`, okButtonProps: { danger: true },
                onOk: () => xoa.mutateAsync(t.id) })}>Xóa</Button>
            </Space>
          ) },
        ]} />
      </Card>
      <Modal open={!!xem} onCancel={() => setXem(null)} footer={null} width={900} title={xem?.nhan}>
        {xem && <iframe title="xem" src={url(`/tep-dinh-kem/${xem.id}/xem-truoc`)} style={{ width: "100%", height: "75vh", border: 0 }} />}
      </Modal>
    </>
  );
}
