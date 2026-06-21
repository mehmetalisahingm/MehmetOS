import { Navigate, Route, Routes } from "react-router-dom";
import { hasToken } from "./api/client";
import { Layout } from "./components/Layout";
import { Approvals } from "./pages/Approvals";
import { Audit } from "./pages/Audit";
import { Chat } from "./pages/Chat";
import { Dashboard } from "./pages/Dashboard";
import { Files } from "./pages/Files";
import { Login } from "./pages/Login";
import { Processes } from "./pages/Processes";
import { Projects } from "./pages/Projects";
import { Settings } from "./pages/Settings";

function Protected() { return hasToken() ? <Layout /> : <Navigate to="/login" replace />; }
export default function App() {
  return <Routes><Route path="/login" element={<Login/>}/><Route element={<Protected/>}><Route index element={<Dashboard/>}/><Route path="chat" element={<Chat/>}/><Route path="processes" element={<Processes/>}/><Route path="files" element={<Files/>}/><Route path="projects" element={<Projects/>}/><Route path="approvals" element={<Approvals/>}/><Route path="audit" element={<Audit/>}/><Route path="settings" element={<Settings/>}/></Route><Route path="*" element={<Navigate to="/"/>}/></Routes>;
}

