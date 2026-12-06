import { Layout, Menu, Tag, Typography } from "antd";
import {
  DashboardOutlined, FileTextOutlined, FormOutlined, PaperClipOutlined, SettingOutlined,
} from "@ant-design/icons";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { vi } from "./ngon_ngu/vi";
import TongQuan from "./trang/TongQuan";
import DanhSachDot from "./trang/DanhSachDot";
import ChiTietDot from "./trang/ChiTietDot";
import DanhSachMau from "./trang/DanhSachMau";
import SoanMau from "./trang/SoanMau";
import ThuVienDinhKem from "./trang/ThuVienDinhKem";
import CaiDat from "./trang/CaiDat";

const { Sider, Content, Header } = Layout;

export default function App() {
  const nav = useNavigate();
  const loc = useLocation();
  const chon = "/" + (loc.pathname.split("/")[1] || "");
  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider width={220} theme="light" style={{ borderRight: "1px solid #f0f0f0" }}>
        <div style={{ padding: "18px 20px 12px" }}>
          <Typography.Title level={5} style={{ margin: 0, color: "#1F6FB2" }}>{vi.tenPhanMem}</Typography.Title>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>Phòng Thanh tra</Typography.Text>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[chon === "/" ? "/" : chon]}
          onClick={(e) => nav(e.key)}
          items={[
            { key: "/", icon: <DashboardOutlined />, label: vi.menu.tongQuan },
            { key: "/dot", icon: <FileTextOutlined />, label: vi.menu.dot },
            { key: "/mau-phieu", icon: <FormOutlined />, label: vi.menu.mauPhieu },
            { key: "/dinh-kem", icon: <PaperClipOutlined />, label: vi.menu.dinhKem },
            { key: "/cai-dat", icon: <SettingOutlined />, label: vi.menu.caiDat },
          ]}
        />
      </Sider>
      <Layout>
        <Header style={{ background: "#fff", height: 48, lineHeight: "48px", padding: "0 24px",
          borderBottom: "1px solid #f0f0f0", display: "flex", justifyContent: "flex-end", alignItems: "center" }}>
          <Tag color="blue" style={{ lineHeight: "22px", height: 24 }}>Bản thử nghiệm (prototype) · chạy cục bộ 127.0.0.1</Tag>
        </Header>
        <Content style={{ padding: 24, background: "#f5f7fa" }}>
          <Routes>
            <Route path="/" element={<TongQuan />} />
            <Route path="/dot" element={<DanhSachDot />} />
            <Route path="/dot/:id" element={<ChiTietDot />} />
            <Route path="/mau-phieu" element={<DanhSachMau />} />
            <Route path="/mau-phieu/:id" element={<SoanMau />} />
            <Route path="/dinh-kem" element={<ThuVienDinhKem />} />
            <Route path="/cai-dat" element={<CaiDat />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}
