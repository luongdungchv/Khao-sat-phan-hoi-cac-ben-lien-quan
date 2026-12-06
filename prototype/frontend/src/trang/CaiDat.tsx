import { App, Button, Card, Col, Descriptions, Modal, Row, Table, Typography } from "antd";
import { PoweroffOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { ngay, useBaoLoi } from "../tien_ich";

interface CaiDatDl { thu_muc_du_lieu: string; csdl: string; phien_ban: string; sao_luu: { ten: string; kich_thuoc: number }[] }
interface NhatKy { id: number; thoi_diem: string; thao_tac: string; doi_tuong: string; chi_tiet: string }

export default function CaiDat() {
  const qc = useQueryClient();
  const { message } = App.useApp();
  const baoLoi = useBaoLoi();
  const cd = useQuery({ queryKey: ["cai-dat"], queryFn: () => api.get<CaiDatDl>("/cai-dat") });
  const nk = useQuery({ queryKey: ["nhat-ky"], queryFn: () => api.get<NhatKy[]>("/nhat-ky") });
  const saoLuu = useMutation({ mutationFn: () => api.post<{ tep: string }>("/he-thong/sao-luu"),
    onSuccess: (r) => { message.success(`Đã sao lưu: ${r.tep}`); qc.invalidateQueries({ queryKey: ["cai-dat"] }); }, onError: baoLoi });

  return (
    <>
      <Typography.Title level={3}>Cài đặt</Typography.Title>
      <Row gutter={16}>
        <Col span={12}>
          <Card title="Phần mềm" style={{ marginBottom: 16 }}>
            <Descriptions column={1} size="small" items={[
              { label: "Phiên bản", children: cd.data?.phien_ban },
              { label: "Thư mục dữ liệu", children: <Typography.Text copyable>{cd.data?.thu_muc_du_lieu}</Typography.Text> },
              { label: "Cơ sở dữ liệu", children: cd.data?.csdl },
            ]} />
            <Button danger icon={<PoweroffOutlined />} style={{ marginTop: 12 }} onClick={() => Modal.confirm({
              title: "Tắt phần mềm?", content: "Backend sẽ dừng; muốn dùng lại hãy bấm lối tắt trên Desktop.",
              okText: "Tắt", okButtonProps: { danger: true },
              onOk: async () => { await api.post("/he-thong/tat"); message.info("Đã tắt phần mềm. Có thể đóng tab này."); },
            })}>Tắt phần mềm</Button>
          </Card>
          <Card title="Sao lưu" extra={<Button onClick={() => saoLuu.mutate()} loading={saoLuu.isPending}>Sao lưu ngay</Button>}>
            <Typography.Paragraph type="secondary">Phần mềm tự sao lưu CSDL mỗi lần khởi động (giữ 30 bản gần nhất). Nên chép thư mục sao lưu ra USB định kỳ.</Typography.Paragraph>
            <Table size="small" rowKey="ten" pagination={{ pageSize: 8 }} dataSource={cd.data?.sao_luu} columns={[
              { title: "Bản sao lưu", dataIndex: "ten" },
              { title: "Dung lượng", dataIndex: "kich_thuoc", align: "right", render: (v: number) => `${(v / 1024).toFixed(0)} KB` },
            ]} />
          </Card>
        </Col>
        <Col span={12}>
          <Card title="Nhật ký thao tác">
            <Table<NhatKy> size="small" rowKey="id" loading={nk.isLoading} dataSource={nk.data} pagination={{ pageSize: 15 }} columns={[
              { title: "Thời điểm", dataIndex: "thoi_diem", width: 130, render: ngay },
              { title: "Thao tác", dataIndex: "thao_tac", width: 150 },
              { title: "Đối tượng", dataIndex: "doi_tuong", width: 120 },
              { title: "Chi tiết", dataIndex: "chi_tiet", ellipsis: true },
            ]} />
          </Card>
        </Col>
      </Row>
    </>
  );
}
