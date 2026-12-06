import { InputNumber, Select, Table, Tooltip, Typography } from "antd";
import { QuestionCircleOutlined } from "@ant-design/icons";
import { useQuery } from "@tanstack/react-query";
import { api, ThamSo } from "../api";

/** Bảng tham số cách tính (dùng chung cho mẫu phiếu và ghi đè của đợt). */
export default function BangThamSo({ giaTri, macDinh, onChange, khoa }: {
  giaTri: Record<string, string | number>;
  macDinh?: Record<string, string | number>;
  onChange: (k: string, v: string | number | undefined) => void;
  khoa?: boolean;
}) {
  const ts = useQuery({ queryKey: ["tham-so"], queryFn: () => api.get<ThamSo>("/tham-so"), staleTime: Infinity });
  return (
    <Table size="small" rowKey="khoa" pagination={false} dataSource={ts.data?.cach_tinh ?? []}
      columns={[
        { title: "Tham số", dataIndex: "nhan", width: 280, render: (v, r) => (
          <span>{v} <Tooltip title={r.huong_dan}><QuestionCircleOutlined style={{ color: "#999" }} /></Tooltip></span>
        ) },
        { title: "Giá trị", width: 220, render: (_, r) => {
          const v = giaTri[r.khoa];
          if (r.lua_chon) {
            return <Select size="small" style={{ width: 200 }} value={v as string | undefined} disabled={khoa} allowClear={!!macDinh}
              placeholder={macDinh ? `Theo mẫu phiếu: ${macDinh[r.khoa]}` : undefined}
              options={r.lua_chon.map((x) => ({ value: x, label: x }))} onChange={(x) => onChange(r.khoa, x)} />;
          }
          return <InputNumber size="small" style={{ width: 200 }} value={v as number | undefined} disabled={khoa}
            placeholder={macDinh ? `Theo mẫu phiếu: ${macDinh[r.khoa]}` : undefined}
            min={0} step={r.khoa === "ty_le_bo_trong_toi_da" ? 0.05 : 1}
            onChange={(x) => onChange(r.khoa, x ?? undefined)} />;
        } },
        { title: "Giải thích", dataIndex: "huong_dan", render: (v) => <Typography.Text type="secondary" style={{ fontSize: 12 }}>{v}</Typography.Text> },
      ]} />
  );
}
