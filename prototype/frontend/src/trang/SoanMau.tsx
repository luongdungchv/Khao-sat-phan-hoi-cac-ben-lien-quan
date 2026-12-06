import { useEffect, useMemo, useState } from "react";
import {
  Alert, App, Breadcrumb, Button, Card, Col, ColorPicker, Descriptions, Form, Input, InputNumber, List, Modal, Row,
  Select, Space, Spin, Switch, Table, Tabs, Tag, Typography,
} from "antd";
import { ArrowDownOutlined, ArrowUpOutlined, DeleteOutlined, DownloadOutlined, PlusOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api, DinhNghia, MauPhieuChiTiet, PhienBan, ThamSo, TieuChi, url } from "../api";
import { vi } from "../ngon_ngu/vi";
import { ngay, taiVe, useBaoLoi } from "../tien_ich";
import BangThamSo from "../thanh_phan/BangThamSo";

const DAI = new Set(["ten_phieu", "tieu_de_bang_diem", "tieu_de_y_kien", "cot_y_kien", "y_kien_bo_qua", "cot_dinh_danh"]);

function doiCho<T>(ds: T[], i: number, j: number): T[] {
  if (j < 0 || j >= ds.length) return ds;
  const m = [...ds];
  [m[i], m[j]] = [m[j], m[i]];
  return m;
}

/** Trình soạn mẫu phiếu: thông tin, nhóm VĐ, tiêu chí, thang điểm, cách tính, xem trước. */
export default function SoanMau() {
  const { id } = useParams();
  const mauId = Number(id);
  const qc = useQueryClient();
  const { message } = App.useApp();
  const baoLoi = useBaoLoi();
  const [pbId, setPbId] = useState<number | null>(null);
  const [dn, setDn] = useState<DinhNghia | null>(null);
  const [doi, setDoi] = useState(false);
  const [xem, setXem] = useState(0);

  const mau = useQuery({ queryKey: ["mau", mauId], queryFn: () => api.get<MauPhieuChiTiet>(`/mau-phieu/${mauId}`) });
  const idHienTai = pbId ?? mau.data?.phien_ban[0]?.id;
  const pb = useQuery({ queryKey: ["phien-ban", idHienTai], enabled: !!idHienTai,
    queryFn: () => api.get<PhienBan>(`/phien-ban-mau/${idHienTai}`) });
  const ts = useQuery({ queryKey: ["tham-so"], queryFn: () => api.get<ThamSo>("/tham-so"), staleTime: Infinity });
  useEffect(() => { if (pb.data) { setDn(structuredClone(pb.data.dinh_nghia)); setDoi(false); } }, [pb.data]);

  const laMoiNhat = idHienTai === mau.data?.phien_ban[0]?.id;
  const congThuc = useQuery({ queryKey: ["kiem-tra-dn", dn], enabled: !!dn && doi,
    queryFn: () => api.post<{ cong_thuc: string[]; canh_bao: string[] }>("/mau-phieu/kiem-tra", { dinh_nghia: chuanHoa(dn!) }) });

  const luu = useMutation({
    mutationFn: (ghiChu: string) => api.put<PhienBan>(`/mau-phieu/${mauId}/dinh-nghia`, { dinh_nghia: chuanHoa(dn!), ghi_chu: ghiChu }),
    onSuccess: (r) => {
      message.success(`Đã lưu phiên bản ${r.so}.`);
      qc.invalidateQueries({ queryKey: ["mau", mauId] });
      qc.invalidateQueries({ queryKey: ["mau-phieu"] });
      qc.setQueryData(["phien-ban", r.id], r);
      setPbId(r.id); setDoi(false); setXem((x) => x + 1);
    },
    onError: baoLoi,
  });

  const nhomOpts = useMemo(() => (dn?.nhom ?? []).map((n) => ({ value: n.ma, label: `${n.ma}: ${n.ten}` })), [dn?.nhom]);
  if (!mau.data || !pb.data || !dn) return <Spin />;
  const sua = (f: (d: DinhNghia) => void) => { const m = structuredClone(dn); f(m); setDn(m); setDoi(true); };
  const p = pb.data;

  const hoiLuu = () => {
    let ghiChu = "";
    Modal.confirm({
      title: p.khoa && laMoiNhat ? `Phiên bản ${p.so} đã khóa (đã dùng cho đợt)` : "Lưu mẫu phiếu",
      content: (
        <Space direction="vertical" style={{ width: "100%" }}>
          {p.khoa && <Alert type="info" showIcon message={`Lưu sẽ tạo phiên bản mới (v${mau.data.phien_ban[0].so + 1}). Đợt cũ vẫn dùng phiên bản ${p.so}.`} />}
          <Input placeholder="Ghi chú thay đổi (tùy chọn)" onChange={(e) => { ghiChu = e.target.value; }} />
        </Space>
      ),
      okText: "Lưu", onOk: () => luu.mutateAsync(ghiChu),
    });
  };

  return (
    <>
      <Breadcrumb items={[{ title: <Link to="/mau-phieu">Mẫu phiếu</Link> }, { title: mau.data.ma }]} style={{ marginBottom: 12 }} />
      <Card style={{ marginBottom: 16 }}>
        <Space style={{ width: "100%", justifyContent: "space-between" }} wrap>
          <Space direction="vertical" size={0}>
            <Typography.Title level={4} style={{ margin: 0 }}>{mau.data.ma}</Typography.Title>
            <Typography.Text type="secondary">{dn.thong_tin.ten_phieu}</Typography.Text>
          </Space>
          <Space wrap>
            <Select style={{ width: 260 }} value={idHienTai} onChange={(v) => setPbId(v)}
              options={mau.data.phien_ban.map((x) => ({ value: x.id,
                label: `Phiên bản ${x.so}${x.khoa ? " (đã khóa)" : ""} – ${ngay(x.ngay_tao)}` }))} />
            <Button icon={<DownloadOutlined />} onClick={() => taiVe(url(`/phien-ban-mau/${p.id}/mau-excel.xlsx`))}>Mẫu Excel nhập liệu</Button>
            <Button onClick={() => taiVe(url(`/phien-ban-mau/${p.id}/dinh-nghia.xlsx`))}>Xuất định nghĩa Excel</Button>
            <Button type="primary" disabled={!doi || !laMoiNhat} loading={luu.isPending} onClick={hoiLuu}>
              {p.khoa ? "Lưu thành phiên bản mới" : "Lưu"}
            </Button>
          </Space>
        </Space>
        {!laMoiNhat && <Alert style={{ marginTop: 12 }} type="info" showIcon message="Đang xem phiên bản cũ (chỉ đọc). Chọn phiên bản mới nhất để sửa." />}
        {doi && <Alert style={{ marginTop: 12 }} type="warning" showIcon message="Có thay đổi chưa lưu." />}
        {congThuc.error && <Alert style={{ marginTop: 12 }} type="error" showIcon message={(congThuc.error as Error).message}
          description={<ul style={{ margin: 0 }}>{((congThuc.error as { chiTiet?: string[] }).chiTiet ?? []).map((x) => <li key={x}>{x}</li>)}</ul>} />}
      </Card>

      <Tabs type="card" items={[
        { key: "tc", label: `Nhóm & tiêu chí (${dn.tieu_chi.length})`, children: (
          <Space direction="vertical" style={{ width: "100%" }} size="middle">
            <Card size="small" title="Nhóm vấn đề (VĐ)" extra={<Button size="small" icon={<PlusOutlined />} disabled={!laMoiNhat}
              onClick={() => sua((d) => { d.nhom.push({ ma: `VĐ${d.nhom.length + 1}`, ten: "Nhóm mới", mau: "#DDEBF7", trong_so: 1, tinh_tbc: true, hien: true }); })}>Thêm nhóm</Button>}>
              <Table size="small" rowKey={(_, i) => String(i)} pagination={false} dataSource={dn.nhom} columns={[
                { title: "Mã", width: 90, render: (_, n, i) => <Input size="small" value={n.ma} disabled={!laMoiNhat}
                  onChange={(e) => sua((d) => { const cu = d.nhom[i].ma; d.nhom[i].ma = e.target.value;
                    d.tieu_chi.forEach((t) => { if (t.nhom === cu) t.nhom = e.target.value; }); })} /> },
                { title: "Tên nhóm", render: (_, n, i) => <Input size="small" value={n.ten} disabled={!laMoiNhat} onChange={(e) => sua((d) => { d.nhom[i].ten = e.target.value; })} /> },
                { title: "Màu", width: 70, render: (_, n, i) => <ColorPicker size="small" value={n.mau} disabled={!laMoiNhat}
                  onChangeComplete={(c) => sua((d) => { d.nhom[i].mau = c.toHexString().toUpperCase().slice(0, 7); })} /> },
                { title: "Trọng số", width: 100, render: (_, n, i) => <InputNumber size="small" min={0} value={n.trong_so} disabled={!laMoiNhat}
                  onChange={(v) => sua((d) => { d.nhom[i].trong_so = v ?? 0; })} /> },
                { title: "Tính TBC", width: 80, render: (_, n, i) => <Switch size="small" checked={n.tinh_tbc} disabled={!laMoiNhat} onChange={(v) => sua((d) => { d.nhom[i].tinh_tbc = v; })} /> },
                { title: "Hiện", width: 70, render: (_, n, i) => <Switch size="small" checked={n.hien} disabled={!laMoiNhat} onChange={(v) => sua((d) => { d.nhom[i].hien = v; })} /> },
                { title: "Số TC", width: 60, render: (_, n) => dn.tieu_chi.filter((t) => t.nhom === n.ma).length },
                { title: "", width: 110, render: (_, __, i) => laMoiNhat && (
                  <Space size={2}>
                    <Button size="small" icon={<ArrowUpOutlined />} onClick={() => sua((d) => { d.nhom = doiCho(d.nhom, i, i - 1); })} />
                    <Button size="small" icon={<ArrowDownOutlined />} onClick={() => sua((d) => { d.nhom = doiCho(d.nhom, i, i + 1); })} />
                    <Button size="small" danger icon={<DeleteOutlined />} onClick={() => sua((d) => { d.nhom.splice(i, 1); })} />
                  </Space>
                ) },
              ]} />
            </Card>
            <Card size="small" title="Tiêu chí (thứ tự dòng = STT)" extra={<Button size="small" icon={<PlusOutlined />} disabled={!laMoiNhat}
              onClick={() => sua((d) => { const stt = d.tieu_chi.length + 1;
                d.tieu_chi.push({ stt, ma: `TC${stt}`, noi_dung: "", nhom: d.nhom[d.nhom.length - 1]?.ma ?? "", trong_so: 1, cot_du_lieu: `TC${stt}` }); })}>Thêm tiêu chí</Button>}>
              <Table<TieuChi> size="small" rowKey={(_, i) => String(i)} pagination={false} dataSource={dn.tieu_chi} scroll={{ y: 520 }}
                columns={[
                  { title: "STT", width: 50, render: (_, __, i) => i + 1 },
                  { title: "Mã", width: 80, render: (_, t, i) => <Input size="small" value={t.ma} disabled={!laMoiNhat} onChange={(e) => sua((d) => { d.tieu_chi[i].ma = e.target.value; })} /> },
                  { title: "Nội dung", render: (_, t, i) => <Input.TextArea autoSize size="small" value={t.noi_dung} disabled={!laMoiNhat}
                    onChange={(e) => sua((d) => { d.tieu_chi[i].noi_dung = e.target.value; })} /> },
                  { title: "Nhóm", width: 150, render: (_, t, i) => <Select size="small" style={{ width: 140 }} value={t.nhom} options={nhomOpts} disabled={!laMoiNhat}
                    onChange={(v) => sua((d) => { d.tieu_chi[i].nhom = v; })} /> },
                  { title: "Trọng số", width: 90, render: (_, t, i) => <InputNumber size="small" min={0} value={t.trong_so} disabled={!laMoiNhat}
                    onChange={(v) => sua((d) => { d.tieu_chi[i].trong_so = v ?? 0; })} /> },
                  { title: "Cột trong tệp Excel", width: 170, render: (_, t, i) => <Input size="small" value={t.cot_du_lieu} disabled={!laMoiNhat}
                    onChange={(e) => sua((d) => { d.tieu_chi[i].cot_du_lieu = e.target.value; })} /> },
                  { title: "", width: 110, render: (_, __, i) => laMoiNhat && (
                    <Space size={2}>
                      <Button size="small" icon={<ArrowUpOutlined />} onClick={() => sua((d) => { d.tieu_chi = doiCho(d.tieu_chi, i, i - 1); })} />
                      <Button size="small" icon={<ArrowDownOutlined />} onClick={() => sua((d) => { d.tieu_chi = doiCho(d.tieu_chi, i, i + 1); })} />
                      <Button size="small" danger icon={<DeleteOutlined />} onClick={() => sua((d) => { d.tieu_chi.splice(i, 1); })} />
                    </Space>
                  ) },
                ]} />
            </Card>
          </Space>
        ) },
        { key: "tt", label: "Thông tin & cột dữ liệu", children: (
          <Card size="small">
            <Form layout="horizontal" labelCol={{ span: 6 }} wrapperCol={{ span: 16 }}>
              {(ts.data?.thong_tin ?? []).filter((f) => f.khoa !== "ma_phieu" && f.khoa !== "file_mau_phieu_pdf").map((f) => (
                <Form.Item key={f.khoa} label={f.nhan} required={f.bat_buoc} extra={f.huong_dan}>
                  {DAI.has(f.khoa)
                    ? <Input.TextArea autoSize disabled={!laMoiNhat} value={dn.thong_tin[f.khoa] ?? ""} onChange={(e) => sua((d) => { d.thong_tin[f.khoa] = e.target.value; })} />
                    : <Input disabled={!laMoiNhat} value={dn.thong_tin[f.khoa] ?? ""} onChange={(e) => sua((d) => { d.thong_tin[f.khoa] = e.target.value; })} />}
                </Form.Item>
              ))}
            </Form>
          </Card>
        ) },
        { key: "thang", label: "Thang điểm", children: (
          <Card size="small" title="Các mức đánh giá" extra={<Button size="small" icon={<PlusOutlined />} disabled={!laMoiNhat}
            onClick={() => sua((d) => { const m = d.thang.length + 1; d.thang.push({ muc: m, nhan: "", gia_tri: m }); })}>Thêm mức</Button>}>
            <Table size="small" rowKey={(_, i) => String(i)} pagination={false} dataSource={dn.thang} columns={[
              { title: "Mức (giá trị trong tệp)", width: 180, render: (_, m, i) => <InputNumber size="small" value={m.muc} disabled={!laMoiNhat} onChange={(v) => sua((d) => { d.thang[i].muc = v ?? 0; })} /> },
              { title: "Nhãn", render: (_, m, i) => <Input size="small" value={m.nhan} disabled={!laMoiNhat} onChange={(e) => sua((d) => { d.thang[i].nhan = e.target.value; })} /> },
              { title: "Giá trị quy đổi khi tính", width: 200, render: (_, m, i) => <InputNumber size="small" value={m.gia_tri} disabled={!laMoiNhat} onChange={(v) => sua((d) => { d.thang[i].gia_tri = v ?? 0; })} /> },
              { title: "", width: 50, render: (_, __, i) => laMoiNhat && <Button size="small" danger icon={<DeleteOutlined />} onClick={() => sua((d) => { d.thang.splice(i, 1); })} /> },
            ]} />
          </Card>
        ) },
        { key: "ct", label: "Cách tính điểm", children: (
          <Row gutter={16}>
            <Col span={15}>
              <Card size="small" title="Tham số mặc định của mẫu phiếu">
                <BangThamSo giaTri={dn.cach_tinh} khoa={!laMoiNhat} onChange={(k, v) => sua((d) => { if (v !== undefined) d.cach_tinh[k] = v; })} />
              </Card>
            </Col>
            <Col span={9}>
              <Card size="small" title="Công thức bằng lời">
                <List size="small" dataSource={(doi ? congThuc.data?.cong_thuc : p.cong_thuc) ?? []} renderItem={(x) => <List.Item>{x}</List.Item>} />
              </Card>
            </Col>
          </Row>
        ) },
        { key: "cot", label: "Cột của mẫu Excel", children: (
          <Card size="small">
            <Descriptions size="small" column={3} items={[
              { label: "Phiên bản", children: `${p.so}${p.khoa ? " (đã khóa)" : ""}` },
              { label: "Mã cấu trúc cột", children: <Typography.Text code>{p.ma_cau_truc}</Typography.Text> },
              { label: "Ghi chú", children: p.ghi_chu },
            ]} />
            <Typography.Paragraph type="secondary">Tệp dữ liệu phải có đúng các cột dưới đây (dấu * là bắt buộc). Mẫu Excel nhập liệu được sinh từ danh sách này.</Typography.Paragraph>
            <Table size="small" rowKey="khoa" pagination={false} dataSource={p.cot} columns={[
              { title: "#", width: 50, render: (_, __, i) => i + 1 },
              { title: "Tên cột", dataIndex: "ten", render: (v, c) => <span>{v}{c.bat_buoc && <b style={{ color: "#c00" }}> *</b>}</span> },
              { title: "Loại", dataIndex: "loai", render: (l: string[]) => l.map((x) => <Tag key={x}>{vi.loaiCot[x]}</Tag>) },
              { title: "Nội dung", dataIndex: "mo_ta" },
            ]} />
          </Card>
        ) },
        { key: "xem", label: "Xem trước mẫu phiếu", children: (
          <Card size="small">
            {doi && <Alert type="info" showIcon style={{ marginBottom: 8 }} message="Bản xem trước là phiên bản đã lưu; lưu để xem thay đổi." />}
            <iframe key={`${p.id}-${xem}`} title="Mẫu phiếu" src={url(`/phien-ban-mau/${p.id}/xem-truoc.pdf`)} style={{ width: "100%", height: "78vh", border: 0 }} />
          </Card>
        ) },
      ]} />
    </>
  );
}

/** Đánh lại STT theo thứ tự dòng; giữ mã/cột dữ liệu người dùng đã đặt. */
function chuanHoa(d: DinhNghia): DinhNghia {
  return { ...d, tieu_chi: d.tieu_chi.map((t, i) => ({ ...t, stt: i + 1 })) };
}
