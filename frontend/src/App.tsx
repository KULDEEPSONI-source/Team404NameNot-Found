import React from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { AgentProvider } from "./store/agentContext";
import { Layout } from "./components/layout/Layout";
import { Dashboard } from "./pages/Dashboard";
import { Agent } from "./pages/Agent";
import { Scanner } from "./pages/Scanner";
import { ApiSecurity } from "./pages/ApiSecurity";
import { Workflows } from "./pages/Workflows";
import { Vulnerabilities } from "./pages/Vulnerabilities";
import { Reports } from "./pages/Reports";
import { Settings } from "./pages/Settings";
import { IntroProvider } from "./components/layout/IntroExperience";

const AnimatedRoutes: React.FC = () => {
  const location = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -6 }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
      >
        <Routes location={location}>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/agent" element={<Agent />} />
          <Route path="/scanner" element={<Scanner />} />
          <Route path="/api-security" element={<ApiSecurity />} />
          <Route path="/workflows" element={<Workflows />} />
          <Route path="/vulnerabilities" element={<Vulnerabilities />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </motion.div>
    </AnimatePresence>
  );
};

export function App() {
  return (
    <IntroProvider>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <AgentProvider>
          <Layout>
            <AnimatedRoutes />
          </Layout>
        </AgentProvider>
      </BrowserRouter>
    </IntroProvider>
  );
}

export default App;
