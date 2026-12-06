import { useMemo, useState } from "react";
import { Alert, Button, Card, Col, Drawer, Empty, Row, Segmented, Space, Statistic, Table, Tag, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api, BanGhi, Dot, KetQua, KiemTraMuc, url } from "../api";
import { BieuDo, lamTron, ngay, taiVe, useBaoLoi } from "../tien_ich";

const MAU_COT = ["#4BACC6", "#9BBB59", "#F79646"];

export default function KetQuaDot({ dot, lamMoi }: { dot: Dot; lamMoi: () => void }) {
  const baoLoi = useBaoLoi();
  const [cap, setCap] = useState<string>("ca_nhan");
  const [chon, setChon] = useState<BanGhi | null>(null);
  const q = useQuery({ queryKey: ["ket-qua", dot.id], queryFn: () => api.get<KetQua>(`/dot/${dot.id}/ket-qua`),
    enabled: !!dot.ngay_tinh });
  const tinh = useMutation({
    mutationFn: () => api.post<{ so_phieu: number; so_nguoi: number }>(`/dot/${dot.id}/tinh-diem`),
    onSuccess: lamMoi, onError: baoLoi,
  });
  const kq = q.data;
  const canTinhLai = dot.trang_thai === "da_nhap" && !!dot.ngay_tinh;

  const cotDiem = useMemo(() => {
    if (!kq) return [] as ColumnsType<BanGhi>;
    const nhomHien = kq.nhom.filter((n) => n.hien);
    return [
      ...nhomHien.map((n) => ({
        title: <span>TB {n.ma}</span>, dataIndex: n.khoa, key: n.khoa, align: "center" as const, width: 80,
        onHeaderCell: () => ({ style: { background: n.mau } }),
        render: (v: number) => lamTron(v, kq.so_le),
        sorter: (a: BanGhi, b: BanGhi) => Number(a[n.khoa] ?? 0) - Number(b[n.khoa] ?? 0),
      })),
      { title: kq.ten_cot["TBC"], dataIndex: "TBC", key: "TBC", align: "center" as const, width: 80,
        onHeaderCell: () => ({ style: { background: "#C4BD97" } }),
        render: (v: number) => <b>{lamTron(v, kq.so_le)}</b>,
        sorter: (a: BanGhi, b: BanGhi) => Number(a.TBC ?? 0) - Number(b.TBC ?? 0), defaultSortOrder: "descend" as const },
    ];
  }, [kq]);

  if (!dot.ngay_tinh) {
    return (
      <Card>
        <Empty description={dot.tep?.length ? "Đã có dữ liệu, chưa tính điểm" : "Chưa có dữ liệu: nhập tệp ở bước 1"}>
          <Button type="primary" disabled={!dot.tep?.length} loading={tinh.isPending} onClick={() => tinh.mutate()}>Tính điểm</Button>
        </Empty>
      </Card>
    );
  }
  if (!kq) return <Card loading />;
  const H = kq.hang;
  const tk = kq.thong_ke;
  const nhanCN = kq.nhan.nhan_ca_nhan || "Cá nhân";
  const nhanDV = kq.nhan.nhan_don_vi || "Đơn vị";
  const donViTheoTen = Object.fromEntries(kq.don_vi.map((r) => [r.ten as string, r]));

  const cotCaNhan: ColumnsType<BanGhi> = [
    { title: nhanCN, dataIndex: "ten", fixed: "left", width: 200, sorter: (a, b) => String(a.ten).localeCompare(String(b.ten), "vi") },
    ...(kq.co_don_vi ? [{ title: nhanDV, dataIndex: H.DON_VI, width: 140,
      filters: kq.don_vi.map((d) => ({ text: String(d.ten), value: String(d.ten) })),
      onFilter: (v: unknown, r: BanGhi) => r[H.DON_VI] === v }] : []),
    { title: "Số phiếu", dataIndex: H.SO_PHIEU, align: "right", width: 80 },
    { title: "Số dòng", dataIndex: "Số dòng", align: "right", width: 80 },
    ...cotDiem,
  ];
  const cotDonVi: ColumnsType<BanGhi> = [
    { title: nhanDV, dataIndex: "ten", width: 200 },
    { title: "Số người", dataIndex: "Số người", align: "right", width: 90 },
    { title: "Số phiếu", dataIndex: H.SO_PHIEU, align: "right", width: 90 },
    ...cotDiem,
  ];
  const cotDong: ColumnsType<BanGhi> = [
    ...(kq.co_don_vi ? [{ title: nhanDV, dataIndex: H.DON_VI, width: 120, fixed: "left" as const }] : []),
    { title: nhanCN, dataIndex: H.CA_NHAN, width: 180, fixed: "left" },
    ...kq.cot_dinh_danh.map((c) => ({ title: c, dataIndex: c, width: 110 })),
    { title: "Số phiếu", dataIndex: H.SO_PHIEU, width: 70, align: "right",
      render: (v: number, r: BanGhi) => r[H.DU_DIEU_KIEN] ? v : <Tag color="default">{v}*</Tag> },
    ...kq.cot_chi_so.map((k) => {
      const n = kq.nhom.find((x) => x.khoa === k || x.tieu_chi.includes(k));
      return { title: kq.ten_cot[k], dataIndex: k, width: 62, align: "center" as const,
        onHeaderCell: () => ({ style: { background: k === "TBC" ? "#C4BD97" : n?.mau } }),
        render: (v: number) => (k.startsWith("TB") || k === "TBC" ? <b>{lamTron(v, kq.so_le)}</b> : lamTron(v, kq.so_le)) };
    }),
  ];

  const bieuDoNguoi = (r: BanGhi) => {
    const nhan = [kq.nhan.nhan_bieu_do_ca_nhan || "Cá nhân"];
    const gt = [r.TBC as number];
    const dv = kq.co_don_vi ? donViTheoTen[String(r[H.DON_VI])] : undefined;
    if (dv) { nhan.push(kq.nhan.nhan_bieu_do_don_vi || "Đơn vị"); gt.push(dv.TBC as number); }
    nhan.push(kq.nhan.nhan_bieu_do_truong || "Trường"); gt.push(kq.truong.TBC as number);
    return { nhan, gt, dv };
  };

  return (
    <Space direction="vertical" style={{ width: "100%" }} size="middle">
      {canTinhLai && <Alert type="warning" showIcon message="Dữ liệu hoặc cách tính đã thay đổi sau lần tính cuối: hãy tính lại." />}
      <Card size="small">
        <Space style={{ width: "100%", justifyContent: "space-between" }}>
          <Space>
            <Button type="primary" loading={tinh.isPending} disabled={dot.trang_thai === "da_duyet"} onClick={() => tinh.mutate()}>Tính lại điểm</Button>
            <Button onClick={() => taiVe(url(`/dot/${dot.id}/tong-hop.xlsx`))}>Tải Excel tổng hợp</Button>
          </Space>
          <Typography.Text type="secondary">Tính lúc {ngay(kq.ngay_tinh)}</Typography.Text>
        </Space>
      </Card>
      <Row gutter={12}>
        {[["Phiếu trong tệp", tk["Số phiếu trong file"]], ["Phiếu hợp lệ dùng để tính", tk["Số phiếu hợp lệ dùng để tính"]],
          ["Số người được đánh giá", tk["Số người được đánh giá"]],
          ["Phiếu bị loại", (tk["Phiếu bị loại: thiếu tên"] ?? 0) + (tk["Phiếu bị loại: bỏ trống toàn bộ"] ?? 0) +
            (tk["Phiếu bị loại: bỏ trống quá tỷ lệ"] ?? 0) + (tk["Phiếu bị loại: chấm đồng loạt"] ?? 0)],
          ["Ô điểm sai thang (bỏ qua)", tk["Số ô điểm không hợp lệ (bỏ qua)"]],
          ["TBC toàn trường", lamTron(kq.truong.TBC as number, kq.so_le)]].map(([t, v]) => (
          <Col span={4} key={String(t)}><Card size="small"><Statistic title={t} value={v as number | string} /></Card></Col>
        ))}
      </Row>
      <Card>
        <Segmented value={cap} onChange={(v) => setCap(String(v))} style={{ marginBottom: 12 }} options={[
          { value: "ca_nhan", label: `Theo ${nhanCN.toLowerCase()}` },
          ...(kq.co_don_vi ? [{ value: "don_vi", label: `Theo ${nhanDV.toLowerCase()}` }] : []),
          { value: "dong", label: "Bảng điểm chi tiết (dòng)" },
          { value: "kiem_tra", label: `Kiểm tra dữ liệu (${kq.kiem_tra.length})` },
          { value: "bieu_do", label: "Biểu đồ" },
        ]} />
        {cap === "ca_nhan" && (
          <Table<BanGhi> size="small" rowKey="ten" dataSource={kq.ca_nhan} columns={cotCaNhan} scroll={{ x: "max-content" }}
            pagination={{ pageSize: 20 }} onRow={(r) => ({ onClick: () => setChon(r), style: { cursor: "pointer" } })} />
        )}
        {cap === "don_vi" && (
          <Table<BanGhi> size="small" rowKey="ten" dataSource={[...kq.don_vi, { ...kq.truong, ten: "Toàn trường" }]}
            columns={cotDonVi} pagination={false} />
        )}
        {cap === "dong" && (
          <Table<BanGhi> size="small" rowKey={(r, i) => `${r[H.CA_NHAN]}-${i}`} dataSource={kq.dong} columns={cotDong}
            scroll={{ x: "max-content" }} pagination={{ pageSize: 25 }} />
        )}
        {cap === "kiem_tra" && (
          <Table<KiemTraMuc> size="small" rowKey={(_, i) => String(i)} dataSource={kq.kiem_tra} columns={[
            { title: "Mức độ", dataIndex: "Mức độ", render: (v) => <Tag color={v === "Lỗi" ? "red" : "gold"}>{v}</Tag> },
            { title: "Tệp", dataIndex: "Tệp" }, { title: "Dòng", dataIndex: "Dòng Excel" },
            { title: "Cột", dataIndex: "Cột" }, { title: "Nội dung", dataIndex: "Nội dung" },
          ]} />
        )}
        {cap === "bieu_do" && (
          <BieuDo height={420} option={{
            title: { text: kq.co_don_vi ? `TBC theo ${nhanDV.toLowerCase()} và toàn trường` : `TBC theo ${nhanCN.toLowerCase()}`, left: "center" },
            tooltip: {}, grid: { left: 50, right: 20, top: 50, bottom: 90 },
            xAxis: { type: "category", axisLabel: { interval: 0, rotate: 30 },
              data: kq.co_don_vi ? [...kq.don_vi.map((d) => String(d.ten)), "Toàn trường"] : kq.ca_nhan.map((r) => String(r.ten)) },
            yAxis: { type: "value", min: 0, max: kq.diem_toi_da },
            series: [{ type: "bar", barMaxWidth: 50, label: { show: true, position: "top", formatter: (p: { value: unknown }) => lamTron(p.value, kq.so_le) },
              data: (kq.co_don_vi ? [...kq.don_vi.map((d) => d.TBC), kq.truong.TBC] : kq.ca_nhan.map((r) => r.TBC)) as number[],
              itemStyle: { color: "#4BACC6" } }],
          }} />
        )}
      </Card>
      <Drawer width={720} open={!!chon} onClose={() => setChon(null)} title={chon ? String(chon.ten) : ""}
        extra={chon && <Button href={url(`/dot/${dot.id}/xem-truoc.pdf?ten=${encodeURIComponent(String(chon.ten))}`)} target="_blank">Xem PDF</Button>}>
        {chon && (() => {
          const { nhan, gt } = bieuDoNguoi(chon);
          return (
            <>
              <Typography.Title level={5}>Điểm trung bình Cá nhân – {kq.co_don_vi ? nhanDV + " – " : ""}Trường</Typography.Title>
              <BieuDo height={320} option={{
                grid: { left: 40, right: 20, top: 30, bottom: 50 }, tooltip: {},
                xAxis: { type: "category", data: nhan, axisLabel: { interval: 0 } },
                yAxis: { type: "value", min: 0, max: kq.diem_toi_da },
                series: [{ type: "bar", barMaxWidth: 70, data: gt.map((v, i) => ({ value: v, itemStyle: { color: MAU_COT[i] } })),
                  label: { show: true, position: "top", formatter: (p: { value: unknown }) => lamTron(p.value, kq.so_le) } }],
              }} />
              <Typography.Title level={5}>Theo nhóm vấn đề</Typography.Title>
              <BieuDo height={300} option={{
                legend: { top: 0 }, tooltip: {}, grid: { left: 40, right: 20, top: 40, bottom: 30 },
                xAxis: { type: "category", data: kq.nhom.filter((n) => n.hien).map((n) => n.ma) },
                yAxis: { type: "value", min: 0, max: kq.diem_toi_da },
                series: [
                  { name: "Cá nhân", type: "bar", data: kq.nhom.filter((n) => n.hien).map((n) => chon[n.khoa] as number), itemStyle: { color: MAU_COT[0] } },
                  ...(kq.co_don_vi && donViTheoTen[String(chon[H.DON_VI])] ? [{ name: nhanDV, type: "bar" as const,
                    data: kq.nhom.filter((n) => n.hien).map((n) => donViTheoTen[String(chon[H.DON_VI])][n.khoa] as number), itemStyle: { color: MAU_COT[1] } }] : []),
                  { name: "Trường", type: "bar", data: kq.nhom.filter((n) => n.hien).map((n) => kq.truong[n.khoa] as number), itemStyle: { color: MAU_COT[2] } },
                ],
              }} />
            </>
          );
        })()}
      </Drawer>
    </Space>
  );
}
