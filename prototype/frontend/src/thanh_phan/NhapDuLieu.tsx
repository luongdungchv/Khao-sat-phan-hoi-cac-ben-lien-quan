import { useState } from "react";
import {
  Alert, App, Button, Card, Col, Empty, Input, Modal, Row, Select, Space, Statistic, Steps, Table, Tag, Tooltip,
  Typography, Upload,
} from "antd";
import { DownloadOutlined, InboxOutlined } from "@ant-design/icons";
import { useMutation } from "@tanstack/react-query";
import { api, Dot, DongDoiChieu, KetQuaKiemTraCot, KiemTraMuc, TepDuLieu, url } from "../api";
import { vi } from "../ngon_ngu/vi";
import { ngay, taiVe, useBaoLoi } from "../tien_ich";

/** Wizard nhập Excel 6 bước (mục 6.1 C2): chỉ cho nhập khi mọi cột bắt buộc khớp hoặc đã được xác nhận ghép. */
export default function NhapDuLieu({ dot, lamMoi }: { dot: Dot; lamMoi: () => void }) {
  const { message } = App.useApp();
  const baoLoi = useBaoLoi();
  const [kt, setKt] = useState<KetQuaKiemTraCot | null>(null);
  const [boGhep, setBoGhep] = useState<Record<string, string>>({});
  const [tenBoGhep, setTenBoGhep] = useState("");
  const [xemLoi, setXemLoi] = useState<{ ten: string; ds: KiemTraMuc[] } | null>(null);
  const khoa = dot.trang_thai === "da_duyet";

  const kiemTraLai = useMutation({
    mutationFn: (b: { sheet?: string; bo_ghep: Record<string, string> }) =>
      api.post<KetQuaKiemTraCot>(`/dot/${dot.id}/tep-du-lieu/kiem-tra-lai`, { tai_len_id: kt!.tai_len_id, ...b }),
    onSuccess: setKt,
    onError: baoLoi,
  });
  const xacNhan = useMutation({
    mutationFn: () => api.post<{ id: number; thong_ke: Record<string, number>; kiem_tra: KiemTraMuc[] }>(
      `/dot/${dot.id}/tep-du-lieu/xac-nhan`,
      { tai_len_id: kt!.tai_len_id, sheet: kt!.sheet, bo_ghep: boGhep, ten_bo_ghep: tenBoGhep }),
    onSuccess: (r) => {
      message.success(`Đã nhập ${r.thong_ke["Số phiếu trong file"]} phiếu.`);
      if (r.kiem_tra.length) setXemLoi({ ten: kt!.ten_goc, ds: r.kiem_tra });
      setKt(null); setBoGhep({}); setTenBoGhep("");
      lamMoi();
    },
    onError: baoLoi,
  });
  const xoaTep = useMutation({ mutationFn: (id: number) => api.del(`/tep-du-lieu/${id}`), onSuccess: lamMoi, onError: baoLoi });

  const ghep = (khoaCot: string, cotTep: string | undefined) => {
    const moi = { ...boGhep };
    if (cotTep) moi[khoaCot] = cotTep;
    else delete moi[khoaCot];
    setBoGhep(moi);
    kiemTraLai.mutate({ sheet: kt!.sheet, bo_ghep: moi });
  };

  const buoc = !kt ? 0 : kt.nhan_dien.chan ? 1 : !kt.doi_chieu.cho_phep ? (kt.nhan_dien.tu_mau ? 2 : 3) : 5;
  const canGhep = kt && !kt.nhan_dien.tu_mau;

  return (
    <Space direction="vertical" style={{ width: "100%" }} size="middle">
      <Card size="small">
        <Space style={{ width: "100%", justifyContent: "space-between" }}>
          <Typography.Text>
            Cách an toàn nhất: <b>tải mẫu Excel nhập liệu của đợt</b>, điền phiếu vào đó rồi tải lên. Mẫu có hàng tiêu đề
            khóa, ô điểm chỉ nhận giá trị trong thang và mã nhận diện phiên bản.
          </Typography.Text>
          <Button icon={<DownloadOutlined />} onClick={() => taiVe(url(`/dot/${dot.id}/mau-excel.xlsx`))}>
            Tải mẫu Excel nhập liệu (v{dot.mau_phieu.phien_ban})
          </Button>
        </Space>
      </Card>

      <Card title="Tải lên tệp dữ liệu">
        <Steps size="small" current={buoc} style={{ marginBottom: 16 }} items={[
          { title: "Chọn tệp" }, { title: "Nhận diện" }, { title: "Đối chiếu cột" }, { title: "Ghép cột" },
          { title: "Kiểm tra giá trị" }, { title: "Xác nhận" },
        ]} />
        {!kt && (
          <Upload.Dragger accept=".xlsx" showUploadList={false} disabled={khoa}
            customRequest={async ({ file, onSuccess, onError }) => {
              const fd = new FormData();
              fd.append("tep", file as Blob);
              try {
                const r = await api.form<KetQuaKiemTraCot>(`/dot/${dot.id}/tep-du-lieu/kiem-tra-cot`, fd);
                setKt(r); setBoGhep({});
                onSuccess?.(r);
              } catch (e) { baoLoi(e); onError?.(e as Error); }
            }}>
            <p className="ant-upload-drag-icon"><InboxOutlined /></p>
            <p>{khoa ? "Đợt đã duyệt: không nhận thêm dữ liệu" : "Kéo thả tệp Excel vào đây hoặc bấm để chọn"}</p>
          </Upload.Dragger>
        )}
        {kt && (
          <Space direction="vertical" style={{ width: "100%" }}>
            <Space wrap>
              <Typography.Text strong>{kt.ten_goc}</Typography.Text>
              <span>Sheet:</span>
              <Select value={kt.sheet} style={{ minWidth: 180 }} options={kt.sheets.map((s) => ({ value: s, label: s }))}
                onChange={(s) => kiemTraLai.mutate({ sheet: s, bo_ghep: boGhep })} />
              <Tag>{kt.so_dong} dòng dữ liệu</Tag>
              <Button onClick={() => { setKt(null); setBoGhep({}); }}>Chọn tệp khác</Button>
            </Space>
            <Alert type={kt.nhan_dien.muc} showIcon message={kt.nhan_dien.thong_bao} />
            {kt.doi_chieu.loi.length > 0 && (
              <Alert type="error" showIcon message="Chưa thể nhập: các cột bắt buộc chưa khớp cấu hình"
                description={<ul style={{ margin: 0, paddingLeft: 18 }}>{kt.doi_chieu.loi.map((x) => <li key={x}>{x}</li>)}</ul>} />
            )}
            {canGhep && kt.bo_ghep_da_luu.length > 0 && (
              <Space>
                <span>Dùng bộ ghép cột đã lưu:</span>
                <Select style={{ minWidth: 240 }} placeholder="Chọn bộ ghép"
                  options={kt.bo_ghep_da_luu.map((b) => ({ value: b.id, label: b.ten }))}
                  onChange={(id) => {
                    const b = kt.bo_ghep_da_luu.find((x) => x.id === id)!;
                    setBoGhep(b.anh_xa);
                    kiemTraLai.mutate({ sheet: kt.sheet, bo_ghep: b.anh_xa });
                  }} />
              </Space>
            )}
            <Table<DongDoiChieu>
              size="small" rowKey="khoa" pagination={false} loading={kiemTraLai.isPending} dataSource={kt.doi_chieu.cot}
              scroll={{ y: 420 }}
              columns={[
                { title: "Cột cấu hình", dataIndex: "ten", width: 220,
                  render: (v, r) => <Tooltip title={r.mo_ta}><span>{v}{r.bat_buoc && <span style={{ color: "#c00" }}> *</span>}</span></Tooltip> },
                { title: "Loại", dataIndex: "loai", width: 150, render: (l: string[]) => l.map((x) => vi.loaiCot[x]).join(", ") },
                { title: "Trạng thái", dataIndex: "trang_thai", width: 190, render: (t: string) => {
                  const s = vi.trangThaiCot[t];
                  return <Tag color={s.mau}>{s.bieuTuong} {s.nhan}</Tag>;
                } },
                { title: "Cột trong tệp", render: (_, r) => {
                  if (canGhep && (r.trang_thai === "thieu" || r.trang_thai === "ghep_tay" || r.trang_thai === "trung")) {
                    return (
                      <Space direction="vertical" size={2} style={{ width: "100%" }}>
                        <Select allowClear showSearch size="small" style={{ width: "100%" }} placeholder="Chọn cột để ghép (bắt buộc xác nhận)"
                          value={boGhep[r.khoa]} onChange={(v) => ghep(r.khoa, v)}
                          options={kt.tieu_de_tep.filter(Boolean).map((h) => ({ value: h, label: h }))} />
                        {r.trang_thai === "thieu" && r.goi_y.slice(0, 2).map((g) => (
                          <Button key={g.chi_so} size="small" type="dashed" onClick={() => ghep(r.khoa, g.cot_tep)}>
                            Dùng gợi ý: “{g.cot_tep.length > 50 ? g.cot_tep.slice(0, 50) + "…" : g.cot_tep}” ({g.ly_do}, {g.diem}%)
                          </Button>
                        ))}
                      </Space>
                    );
                  }
                  return <span>{r.cot_tep ?? ""} {r.ghi_chu && <Typography.Text type="secondary"> – {r.ghi_chu}</Typography.Text>}</span>;
                } },
              ]}
            />
            {kt.doi_chieu.cot_thua.length > 0 && (
              <Alert type="info" showIcon message={`➕ Cột thừa trong tệp (bị bỏ qua): ${kt.doi_chieu.cot_thua.map((c) => c.ten).join(", ")}`} />
            )}
            {kt.doi_chieu.canh_bao.length > 0 && (
              <Alert type="warning" showIcon message="Cảnh báo"
                description={<ul style={{ margin: 0, paddingLeft: 18 }}>{kt.doi_chieu.canh_bao.map((x) => <li key={x}>{x}</li>)}</ul>} />
            )}
            {Object.keys(boGhep).length > 0 && (
              <Space>
                <span>Lưu cách ghép thành bộ ghép cột để dùng lại:</span>
                <Input style={{ width: 280 }} placeholder="Tên bộ ghép (để trống nếu không lưu)" value={tenBoGhep}
                  onChange={(e) => setTenBoGhep(e.target.value)} />
              </Space>
            )}
            <Space>
              <Button type="primary" disabled={!kt.duoc_nhap} loading={xacNhan.isPending} onClick={() => xacNhan.mutate()}>
                Kiểm tra giá trị và xác nhận nhập
              </Button>
              {!kt.duoc_nhap && <Typography.Text type="danger">Chưa đủ điều kiện nhập: xem các dòng ❌/🔁 ở trên.</Typography.Text>}
            </Space>
          </Space>
        )}
      </Card>

      <Card title="Các tệp đã nhập của đợt">
        <Table<TepDuLieu>
          size="small" rowKey="id" pagination={false} dataSource={dot.tep}
          locale={{ emptyText: <Empty description="Chưa có tệp dữ liệu" /> }}
          columns={[
            { title: "Tệp", dataIndex: "ten_goc" },
            { title: "Sheet", dataIndex: "sheet" },
            { title: "Nguồn", render: (_, t) => t.tu_mau ? <Tag color="green">Mẫu của phần mềm</Tag> :
              <Tag color="orange">Tệp ngoài ({t.ghep_tay} cột ghép tay)</Tag> },
            { title: "Số phiếu", render: (_, t) => t.thong_ke["Số phiếu trong file"], align: "right" },
            { title: "Lỗi / cảnh báo", render: (_, t) => <Space><Tag color={t.so_loi ? "red" : "default"}>{t.so_loi} lỗi</Tag>
              <Tag color={t.so_canh_bao ? "gold" : "default"}>{t.so_canh_bao} cảnh báo</Tag></Space> },
            { title: "Ngày tải", dataIndex: "ngay_tai", render: ngay },
            { title: "", render: (_, t) => (
              <Space>
                <Button size="small" onClick={async () => {
                  try {
                    const r = await api.get<{ kiem_tra: KiemTraMuc[] }>(`/tep-du-lieu/${t.id}/kiem-tra`);
                    setXemLoi({ ten: t.ten_goc, ds: r.kiem_tra });
                  } catch (e) { baoLoi(e); }
                }}>Xem kiểm tra</Button>
                <Button size="small" onClick={() => taiVe(url(`/tep-du-lieu/${t.id}/tep-loi.xlsx`))}>Xuất tệp lỗi</Button>
                <Button size="small" danger disabled={khoa} onClick={() => Modal.confirm({
                  title: `Xóa tệp ${t.ten_goc}?`, okText: "Xóa", okButtonProps: { danger: true },
                  onOk: () => xoaTep.mutateAsync(t.id),
                })}>Xóa</Button>
              </Space>
            ) },
          ]}
        />
      </Card>

      <Modal title={`Kết quả kiểm tra giá trị – ${xemLoi?.ten ?? ""}`} open={!!xemLoi} onCancel={() => setXemLoi(null)}
        footer={null} width={900}>
        {xemLoi && (
          <>
            <Row gutter={16} style={{ marginBottom: 12 }}>
              <Col span={8}><Statistic title="Lỗi" value={xemLoi.ds.filter((x) => x["Mức độ"] === "Lỗi").length} valueStyle={{ color: "#c00" }} /></Col>
              <Col span={8}><Statistic title="Cảnh báo" value={xemLoi.ds.filter((x) => x["Mức độ"] === "Cảnh báo").length} /></Col>
            </Row>
            <Table<KiemTraMuc> size="small" rowKey={(_, i) => String(i)} dataSource={xemLoi.ds} pagination={{ pageSize: 12 }}
              columns={[
                { title: "Mức độ", dataIndex: "Mức độ", width: 100, render: (v) => <Tag color={v === "Lỗi" ? "red" : "gold"}>{v}</Tag> },
                { title: "Dòng", dataIndex: "Dòng Excel", width: 70 },
                { title: "Cột", dataIndex: "Cột", width: 120 },
                { title: "Nội dung", dataIndex: "Nội dung" },
              ]} />
          </>
        )}
      </Modal>
    </Space>
  );
}
