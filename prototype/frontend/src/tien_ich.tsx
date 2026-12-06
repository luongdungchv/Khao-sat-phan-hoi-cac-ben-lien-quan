import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import { App } from "antd";
import { LoiApi } from "./api";

/** Làm tròn kiểu thông thường (4.25 → 4.3), giống lõi Python (ROUND_HALF_UP). */
export function lamTron(x: unknown, soLe = 1): string {
  if (x === null || x === undefined || typeof x !== "number" || Number.isNaN(x)) return "";
  // Dịch dấu thập phân trên chuỗi (như Decimal(str(x)) bên Python) để tránh sai số nhị phân: 4.35 → 4.4.
  const v = Number(Math.round(Number(`${Math.abs(x)}e${soLe}`)) + `e-${soLe}`);
  return (x < 0 ? -v : v).toFixed(soLe);
}

export function ngay(s: string | null | undefined): string {
  if (!s) return "";
  const d = new Date(s);
  return d.toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}

/** Hiện lỗi API bằng thông báo của Ant Design. */
export function useBaoLoi() {
  const { message, modal } = App.useApp();
  return (e: unknown) => {
    if (e instanceof LoiApi && e.chiTiet.length) {
      modal.error({
        title: e.message,
        width: 640,
        content: (
          <ul style={{ paddingLeft: 18, maxHeight: 360, overflow: "auto" }}>
            {e.chiTiet.map((x, i) => <li key={i}>{x}</li>)}
          </ul>
        ),
      });
    } else {
      message.error(e instanceof Error ? e.message : String(e));
    }
  };
}

/** Biểu đồ ECharts tối giản (không cần thư viện bọc thêm). */
export function BieuDo({ option, height = 360 }: { option: echarts.EChartsOption; height?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  useEffect(() => {
    if (!ref.current) return;
    chart.current = echarts.init(ref.current);
    const ro = new ResizeObserver(() => chart.current?.resize());
    ro.observe(ref.current);
    return () => {
      ro.disconnect();
      chart.current?.dispose();
    };
  }, []);
  useEffect(() => {
    chart.current?.setOption(option, true);
  }, [option]);
  return <div ref={ref} style={{ width: "100%", height }} />;
}

export function taiVe(duongDan: string) {
  const a = document.createElement("a");
  a.href = duongDan;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
}
