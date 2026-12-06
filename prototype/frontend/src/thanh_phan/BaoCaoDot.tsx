import { useEffect, useState } from "react";
import {
  Alert, App, Button, Card, Col, Empty, Progress, Row, Select, Space, Switch, Table, Tag, Typography,
} from "antd";
import { ArrowDownOutlined, ArrowUpOutlined, DeleteOutlined, PlusOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, DinhKemDot, Dot, KetQua, LanXuat, TepDinhKem, url, Viec } from "../api";
import { vi } from "../ngon_ngu/vi";
import { ngay, taiVe, useBaoLoi } from "../tien_ich";

export default function BaoCaoDot({ dot, lamMoi }: { dot: Dot; lamMoi: () => void }) {
  const { message } = App.useApp();
  const qc = useQueryClient();
  const baoLoi = useBaoLoi();
  const [nguoi, setNguoi] = useState<string>();
  const [phienXem, setPhienXem] = useState(0);
  const [dk, setDk] = useState<DinhKemDot[]>(dot.dinh_kem ?? []);
  const [viecId, setViecId] = useState<number | null>(null);
  useEffect(() => setDk(dot.dinh_kem ?? []), [dot.dinh_kem]);

  const kq = useQuery({ queryKey: ["ket-qua", dot.id], queryFn: () => api.get<KetQua>(`/dot/${dot.id}/ket-qua`),
    enabled: !!dot.ngay_tinh });
  const teps = useQuery({ queryKey: ["tep-dinh-kem"], queryFn: () => api.get<TepDinhKem[]>("/tep-dinh-kem") });
  const viec = useQuery({
    queryKey: ["viec", viecId], queryFn: () => api.get<Viec>(`/viec/${viecId}`), enabled: viecId !== null,
    refetchInterval: (q) => (q.state.data && ["xong", "loi", "da_huy"].includes(q.state.data.trang_thai) ? false : 700),
  });
  useEffect(() => {
    if (viec.data && ["xong", "loi", "da_huy"].includes(viec.data.trang_thai)) lamMoi();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viec.data?.trang_thai]);

  const suaDot = useMutation({ mutationFn: (b: Partial<Dot>) => api.patch(`/dot/${dot.id}`, b), onSuccess: lamMoi, onError: baoLoi });
  const luuDk = useMutation({
    mutationFn: () => api.put(`/dot/${dot.id}/dinh-kem`, dk.map(({ tep_id, vi_tri, pham_vi, gia_tri }) => ({ tep_id, vi_tri, pham_vi, gia_tri }))),
    onSuccess: () => { message.success("Đã lưu cấu hình tệp đính kèm."); lamMoi(); setPhienXem((x) => x + 1); },
    onError: baoLoi,
  });
  const xuat = useMutation({
    mutationFn: () => api.post<{ viec_id: number }>(`/dot/${dot.id}/xuat-pdf`),
    onSuccess: (r) => setViecId(r.viec_id), onError: baoLoi,
  });

  if (!dot.ngay_tinh || !kq.data) return <Card><Empty description="Tính điểm trước khi xuất báo cáo" /></Card>;
  const dsNguoi = kq.data.ca_nhan.map((r) => String(r.ten)).sort((a, b) => a.localeCompare(b, "vi"));
  const dsDonVi = kq.data.don_vi.map((r) => String(r.ten));
  const dangChay = viec.data && ["cho", "dang_chay"].includes(viec.data.trang_thai);
  const doi = (i: number, b: Partial<DinhKemDot>) => setDk(dk.map((x, j) => (j === i ? { ...x, ...b } : x)));
  const doiCho = (i: number, j: number) => {
    if (j < 0 || j >= dk.length) return;
    const m = [...dk];
    [m[i], m[j]] = [m[j], m[i]];
    setDk(m);
  };

  return (
    <Row gutter={16}>
      <Col span={10}>
        <Space direction="vertical" style={{ width: "100%" }} size="middle">
          <Card title="Tùy chọn in" size="small">
            <Space direction="vertical">
              <Space><Switch checked={dot.dau_chim} onChange={(v) => suaDot.mutate({ dau_chim: v })} />
                Dấu chìm “BẢN NHÁP” khi đợt chưa duyệt</Space>
              <Space><Switch checked={dot.danh_so_trang} onChange={(v) => suaDot.mutate({ danh_so_trang: v })} />Đánh số trang</Space>
              {dot.trang_thai !== "da_duyet" && dot.dau_chim && (
                <Alert type="info" showIcon message="Đợt chưa duyệt: PDF sẽ có dấu chìm BẢN NHÁP. Duyệt đợt ở đầu trang để in bản chính thức." />
              )}
            </Space>
          </Card>
          <Card title="Tệp đính kèm vào báo cáo" size="small"
            extra={<Button size="small" icon={<PlusOutlined />} disabled={!teps.data?.length}
              onClick={() => setDk([...dk, { tep_id: teps.data![0].id, vi_tri: "cuoi", pham_vi: "tat_ca", gia_tri: [] }])}>Thêm</Button>}>
            {!teps.data?.length && <Typography.Text type="secondary">Thư viện chưa có tệp. Tải lên ở mục “Tệp đính kèm”.</Typography.Text>}
            {dk.map((x, i) => (
              <Card key={i} size="small" style={{ marginBottom: 8 }} styles={{ body: { padding: 8 } }}>
                <Space direction="vertical" style={{ width: "100%" }} size={4}>
                  <Space style={{ width: "100%" }}>
                    <Select style={{ width: 230 }} value={x.tep_id} onChange={(v) => doi(i, { tep_id: v })}
                      options={(teps.data ?? []).map((t) => ({ value: t.id, label: `${t.nhan} (${t.so_trang} tr.)` }))} />
                    <Select style={{ width: 130 }} value={x.vi_tri} onChange={(v) => doi(i, { vi_tri: v })}
                      options={Object.entries(vi.viTriDinhKem).map(([value, label]) => ({ value, label }))} />
                    <Button size="small" icon={<ArrowUpOutlined />} onClick={() => doiCho(i, i - 1)} />
                    <Button size="small" icon={<ArrowDownOutlined />} onClick={() => doiCho(i, i + 1)} />
                    <Button size="small" danger icon={<DeleteOutlined />} onClick={() => setDk(dk.filter((_, j) => j !== i))} />
                  </Space>
                  <Space style={{ width: "100%" }}>
                    <Select style={{ width: 150 }} value={x.pham_vi} onChange={(v) => doi(i, { pham_vi: v, gia_tri: [] })}
                      options={Object.entries(vi.phamViDinhKem).filter(([k]) => k !== "don_vi" || kq.data!.co_don_vi)
                        .map(([value, label]) => ({ value, label }))} />
                    {x.pham_vi !== "tat_ca" && (
                      <Select mode="multiple" style={{ minWidth: 270 }} value={x.gia_tri} onChange={(v) => doi(i, { gia_tri: v })}
                        placeholder={x.pham_vi === "don_vi" ? "Chọn đơn vị" : "Chọn người"}
                        options={(x.pham_vi === "don_vi" ? dsDonVi : dsNguoi).map((v) => ({ value: v, label: v }))} />
                    )}
                  </Space>
                </Space>
              </Card>
            ))}
            <Button type="primary" size="small" onClick={() => luuDk.mutate()} loading={luuDk.isPending}>Lưu cấu hình đính kèm</Button>
          </Card>
          <Card title="Xuất hàng loạt" size="small">
            <Space direction="vertical" style={{ width: "100%" }}>
              <Space>
                <Button type="primary" disabled={!!dangChay} onClick={() => xuat.mutate()} loading={xuat.isPending}>
                  Xuất PDF cho {dsNguoi.length} người
                </Button>
                {dangChay && <Button danger onClick={() => api.post(`/viec/${viecId}/huy`)}>Hủy</Button>}
              </Space>
              {viec.data && (
                <>
                  <Progress percent={Math.round(viec.data.tien_do * 100)}
                    status={viec.data.trang_thai === "loi" ? "exception" : viec.data.trang_thai === "xong" ? "success" : "active"} />
                  <Typography.Text type={viec.data.trang_thai === "loi" ? "danger" : "secondary"}>
                    {vi.trangThaiViec[viec.data.trang_thai]}: {viec.data.thong_bao}
                  </Typography.Text>
                </>
              )}
              <Table<LanXuat> size="small" rowKey="id" pagination={false} dataSource={dot.lan_xuat}
                locale={{ emptyText: "Chưa xuất lần nào" }}
                columns={[
                  { title: "Lần", dataIndex: "id", width: 50 },
                  { title: "Thời điểm", dataIndex: "ngay_tao", render: ngay },
                  { title: "Số tệp", dataIndex: "so_tep", align: "right" },
                  { title: "", dataIndex: "trang_thai", render: (t) => <Tag color={t === "xong" ? "green" : t === "loi" ? "red" : "default"}>{vi.trangThaiViec[t] ?? t}</Tag> },
                  { title: "", render: (_, x) => x.trang_thai === "xong" && (
                    <Space>
                      <Button size="small" onClick={() => taiVe(url(`/lan-xuat/${x.id}/tai.zip`))}>Tải ZIP</Button>
                      <Button size="small" onClick={() => api.post(`/lan-xuat/${x.id}/mo-thu-muc`).catch(baoLoi)}>Mở thư mục</Button>
                    </Space>
                  ) },
                ]} />
            </Space>
          </Card>
        </Space>
      </Col>
      <Col span={14}>
        <Card title="Xem trước PDF của một người" size="small"
          extra={<Select showSearch style={{ width: 280 }} placeholder="Chọn người" value={nguoi} onChange={setNguoi}
            options={dsNguoi.map((n) => ({ value: n, label: n }))} />}>
          {nguoi ? (
            <iframe key={`${nguoi}-${phienXem}-${dot.dau_chim}-${dot.danh_so_trang}-${dot.trang_thai}`}
              title="Xem trước" style={{ width: "100%", height: "75vh", border: "1px solid #eee" }}
              src={url(`/dot/${dot.id}/xem-truoc.pdf?ten=${encodeURIComponent(nguoi)}`)} />
          ) : <Empty description="Chọn một người để xem đúng bản PDF sẽ được xuất" />}
          <Button style={{ marginTop: 8 }} disabled={!nguoi} onClick={() => { setPhienXem((x) => x + 1); qc.invalidateQueries({ queryKey: ["dot", dot.id] }); }}>Làm mới bản xem</Button>
        </Card>
      </Col>
    </Row>
  );
}
