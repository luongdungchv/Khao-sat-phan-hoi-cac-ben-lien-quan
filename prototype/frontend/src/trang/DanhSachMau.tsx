import { useState } from "react";
import { App, Button, Card, Form, Input, Modal, Select, Space, Table, Tag, Typography, Upload } from "antd";
import { DownloadOutlined, PlusOutlined, UploadOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api, MauPhieuTomTat, url } from "../api";
import { ngay, taiVe, useBaoLoi } from "../tien_ich";

export default function DanhSachMau() {
  const nav = useNavigate();
  const qc = useQueryClient();
  const { message } = App.useApp();
  const baoLoi = useBaoLoi();
  const [mo, setMo] = useState(false);
  const [form] = Form.useForm();
  const q = useQuery({ queryKey: ["mau-phieu"], queryFn: () => api.get<MauPhieuTomTat[]>("/mau-phieu") });
  const tao = useMutation({
    mutationFn: (v: { ma: string; tu_phien_ban_id?: number }) => api.post<{ id: number }>("/mau-phieu", v),
    onSuccess: (r) => { qc.invalidateQueries({ queryKey: ["mau-phieu"] }); setMo(false); nav(`/mau-phieu/${r.id}`); },
    onError: baoLoi,
  });
  const xoa = useMutation({
    mutationFn: (id: number) => api.del(`/mau-phieu/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["mau-phieu"] }), onError: baoLoi,
  });

  return (
    <>
      <Space style={{ width: "100%", justifyContent: "space-between" }}>
        <Typography.Title level={3}>Mẫu phiếu</Typography.Title>
        <Space>
          <Upload accept=".xlsx" showUploadList={false} customRequest={async ({ file, onSuccess, onError }) => {
            const fd = new FormData();
            fd.append("tep", file as Blob);
            try {
              const r = await api.form<{ id: number; so: number }>("/mau-phieu/nhap-excel", fd);
              message.success(`Đã nhập định nghĩa (phiên bản ${r.so}).`);
              qc.invalidateQueries({ queryKey: ["mau-phieu"] });
              onSuccess?.(r);
            } catch (e) { baoLoi(e); onError?.(e as Error); }
          }}>
            <Button icon={<UploadOutlined />}>Nhập định nghĩa từ Excel</Button>
          </Upload>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => { form.resetFields(); setMo(true); }}>Tạo mẫu phiếu</Button>
        </Space>
      </Space>
      <Card>
        <Table<MauPhieuTomTat> rowKey="id" loading={q.isLoading} dataSource={q.data}
          columns={[
            { title: "Mã", dataIndex: "ma", render: (v, m) => <a onClick={() => nav(`/mau-phieu/${m.id}`)}>{v}</a> },
            { title: "Tên phiếu", dataIndex: "ten" },
            { title: "Cấu trúc", render: (_, m) => `${m.phien_ban_moi.so_nhom} nhóm · ${m.phien_ban_moi.so_tieu_chi} tiêu chí` },
            { title: "Phiên bản mới nhất", render: (_, m) => <Space>v{m.phien_ban_moi.so}
              {m.phien_ban_moi.khoa ? <Tag color="gold">đã khóa (đã dùng)</Tag> : <Tag color="green">đang soạn</Tag>}</Space> },
            { title: "Số đợt", dataIndex: "so_dot", align: "right" },
            { title: "Cập nhật", render: (_, m) => ngay(m.phien_ban_moi.ngay_tao) },
            { title: "", render: (_, m) => (
              <Space>
                <Button size="small" onClick={() => nav(`/mau-phieu/${m.id}`)}>Soạn</Button>
                <Button size="small" icon={<DownloadOutlined />} onClick={() => taiVe(url(`/phien-ban-mau/${m.phien_ban_moi.id}/mau-excel.xlsx`))}>Mẫu Excel nhập liệu</Button>
                <Button size="small" danger disabled={m.so_dot > 0} onClick={() => Modal.confirm({
                  title: `Xóa mẫu phiếu ${m.ma}?`, content: "Mẫu được chuyển vào thùng rác.", okButtonProps: { danger: true },
                  onOk: () => xoa.mutateAsync(m.id),
                })}>Xóa</Button>
              </Space>
            ) },
          ]} />
      </Card>
      <Modal title="Tạo mẫu phiếu" open={mo} onCancel={() => setMo(false)} onOk={() => form.submit()} confirmLoading={tao.isPending} okText="Tạo">
        <Form form={form} layout="vertical" onFinish={(v) => tao.mutate(v)}>
          <Form.Item name="ma" label="Mã phiếu (không dấu, không khoảng trắng)"
            rules={[{ required: true }, { pattern: /^[A-Za-z0-9_-]+$/, message: "Chỉ gồm chữ không dấu, số, _ và -" }]}>
            <Input placeholder="Ví dụ: CuuSV_DH" />
          </Form.Item>
          <Form.Item name="tu_phien_ban_id" label="Sao chép từ mẫu có sẵn (để trống = mẫu trắng)">
            <Select allowClear options={(q.data ?? []).map((m) => ({ value: m.phien_ban_moi.id, label: `${m.ma} – v${m.phien_ban_moi.so}` }))} />
          </Form.Item>
        </Form>
      </Modal>
    </>
  );
}
