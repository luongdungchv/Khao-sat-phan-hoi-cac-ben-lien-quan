import { useState } from "react";
import { Button, Card, Form, Input, Modal, Select, Space, Table, Tag, Typography } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api, Dot, MauPhieuTomTat } from "../api";
import { vi } from "../ngon_ngu/vi";
import { lamTron, ngay, useBaoLoi } from "../tien_ich";

export default function DanhSachDot() {
  const nav = useNavigate();
  const qc = useQueryClient();
  const baoLoi = useBaoLoi();
  const [mo, setMo] = useState(false);
  const [form] = Form.useForm();
  const dots = useQuery({ queryKey: ["dot"], queryFn: () => api.get<Dot[]>("/dot") });
  const maus = useQuery({ queryKey: ["mau-phieu"], queryFn: () => api.get<MauPhieuTomTat[]>("/mau-phieu") });

  const tao = useMutation({
    mutationFn: (v: Record<string, string>) => api.post<Dot>("/dot", { ...v, phien_ban_mau_id: Number(v.phien_ban_mau_id) }),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: ["dot"] });
      setMo(false);
      nav(`/dot/${d.id}`);
    },
    onError: baoLoi,
  });

  return (
    <>
      <Space style={{ width: "100%", justifyContent: "space-between" }}>
        <Typography.Title level={3}>Đợt khảo sát</Typography.Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => { form.resetFields(); setMo(true); }}>Tạo đợt</Button>
      </Space>
      <Card>
        <Table<Dot>
          rowKey="id"
          loading={dots.isLoading}
          dataSource={dots.data}
          onRow={(d) => ({ onClick: () => nav(`/dot/${d.id}`), style: { cursor: "pointer" } })}
          columns={[
            { title: "Tên đợt", dataIndex: "ten" },
            { title: "Mẫu phiếu", render: (_, d) => `${d.mau_phieu.ma} (v${d.mau_phieu.phien_ban})` },
            { title: "Năm học", dataIndex: "nam_hoc" },
            { title: "Học kỳ", dataIndex: "hoc_ky", render: (v) => v || "Cả năm" },
            { title: "Trạng thái", dataIndex: "trang_thai", render: (v, d) => <Tag color={vi.mauTrangThaiDot[v]}>{d.nhan_trang_thai}</Tag> },
            { title: "Số người", dataIndex: "so_nguoi", align: "right" },
            { title: "TBC trường", dataIndex: "tbc_truong", align: "right", render: (v) => lamTron(v, 2) },
            { title: "Ngày tạo", dataIndex: "ngay_tao", render: ngay },
          ]}
        />
      </Card>
      <Modal title="Tạo đợt khảo sát" open={mo} onCancel={() => setMo(false)} onOk={() => form.submit()}
        okText="Tạo" confirmLoading={tao.isPending}>
        <Form form={form} layout="vertical" onFinish={(v) => tao.mutate(v)} initialValues={{ nam_hoc: "2025-2026", hoc_ky: "I" }}>
          <Form.Item name="ten" label="Tên đợt" rules={[{ required: true }]}>
            <Input placeholder="Ví dụ: Học sinh đánh giá GV bộ môn – HK I 2025-2026" />
          </Form.Item>
          <Form.Item name="phien_ban_mau_id" label="Mẫu phiếu (phiên bản mới nhất)" rules={[{ required: true }]}>
            <Select options={(maus.data ?? []).map((m) => ({ value: m.phien_ban_moi.id,
              label: `${m.ma} – v${m.phien_ban_moi.so} – ${m.ten}` }))} />
          </Form.Item>
          <Space>
            <Form.Item name="nam_hoc" label="Năm học" rules={[{ required: true }]}><Input style={{ width: 160 }} /></Form.Item>
            <Form.Item name="hoc_ky" label="Học kỳ (để trống nếu cả năm)"><Input style={{ width: 160 }} /></Form.Item>
          </Space>
        </Form>
      </Modal>
    </>
  );
}
