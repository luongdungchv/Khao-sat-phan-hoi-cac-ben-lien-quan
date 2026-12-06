import { Button, Card, Col, Empty, List, Row, Statistic, Tag, Typography } from "antd";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api, Dot, MauPhieuTomTat } from "../api";
import { vi } from "../ngon_ngu/vi";
import { BieuDo, lamTron, ngay } from "../tien_ich";

export default function TongQuan() {
  const nav = useNavigate();
  const dots = useQuery({ queryKey: ["dot"], queryFn: () => api.get<Dot[]>("/dot") });
  const maus = useQuery({ queryKey: ["mau-phieu"], queryFn: () => api.get<MauPhieuTomTat[]>("/mau-phieu") });
  const ds = dots.data ?? [];
  const daTinh = ds.filter((d) => d.tbc_truong !== null);

  return (
    <>
      <Typography.Title level={3}>Tổng quan</Typography.Title>
      <Row gutter={16}>
        <Col span={6}><Card><Statistic title="Đợt khảo sát" value={ds.length} /></Card></Col>
        <Col span={6}><Card><Statistic title="Đợt đã tính điểm" value={daTinh.length} /></Card></Col>
        <Col span={6}><Card><Statistic title="Đợt đã duyệt" value={ds.filter((d) => d.trang_thai === "da_duyet").length} /></Card></Col>
        <Col span={6}><Card><Statistic title="Mẫu phiếu" value={maus.data?.length ?? 0} /></Card></Col>
      </Row>
      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={14}>
          <Card title="Điểm TBC toàn trường theo đợt">
            {daTinh.length ? (
              <BieuDo
                height={320}
                option={{
                  grid: { left: 40, right: 20, top: 24, bottom: 70 },
                  tooltip: {},
                  xAxis: { type: "category", data: daTinh.map((d) => d.ten), axisLabel: { interval: 0, width: 160, overflow: "break" } },
                  yAxis: { type: "value", min: 0 },
                  series: [{ type: "bar", data: daTinh.map((d) => Number(lamTron(d.tbc_truong, 2))), itemStyle: { color: "#F79646" },
                    label: { show: true, position: "top" }, barMaxWidth: 60 }],
                }}
              />
            ) : <Empty description="Chưa có đợt nào được tính điểm" />}
          </Card>
        </Col>
        <Col span={10}>
          <Card title="Đợt gần đây" extra={<Button type="link" onClick={() => nav("/dot")}>Tất cả</Button>}>
            <List
              dataSource={ds.slice(0, 6)}
              locale={{ emptyText: <Empty description="Chưa có đợt khảo sát" /> }}
              renderItem={(d) => (
                <List.Item onClick={() => nav(`/dot/${d.id}`)} style={{ cursor: "pointer" }}
                  extra={<Tag color={vi.mauTrangThaiDot[d.trang_thai]}>{d.nhan_trang_thai}</Tag>}>
                  <List.Item.Meta title={d.ten}
                    description={`${d.mau_phieu.ma} v${d.mau_phieu.phien_ban} · ${d.nam_hoc}${d.hoc_ky ? " · HK " + d.hoc_ky : ""} · ${ngay(d.ngay_tao)}`} />
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>
    </>
  );
}
