import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Box } from '@mui/material';
import Layout from './components/Layout/Layout';
import ChatInterface from './components/Chat/ChatInterface';
import DocumentManager from './components/Documents/DocumentManager';
import EvaluationDashboard from './components/Evaluation/EvaluationDashboard';
import AdminDashboard from './components/Admin/AdminDashboard';
import SettingsPage from './components/Settings/SettingsPage';

function App() {
  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/chat" replace />} />
          <Route path="/chat" element={<ChatInterface />} />
          <Route path="/chat/:assistantType" element={<ChatInterface />} />
          <Route path="/documents" element={<DocumentManager />} />
          <Route path="/evaluation" element={<EvaluationDashboard />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/admin" element={<AdminDashboard />} />
        </Routes>
      </Layout>
    </Box>
  );
}

export default App;