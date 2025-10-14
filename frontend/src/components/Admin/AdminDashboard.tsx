import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Grid,
  Card,
  CardContent,
  CardActions,
  Tab,
  Tabs,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Switch,
  FormControlLabel,
  Accordion,
  AccordionSummary,
  AccordionDetails,
} from '@mui/material';
import {
  Dashboard as DashboardIcon,
  Settings as SettingsIcon,
  People as UsersIcon,
  Storage as DatabaseIcon,
  Security as SecurityIcon,
  Analytics as AnalyticsIcon,
  ExpandMore as ExpandMoreIcon,
  Refresh as RefreshIcon,
  Save as SaveIcon,
  Warning as WarningIcon,
  CheckCircle as SuccessIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { format } from 'date-fns';
import toast from 'react-hot-toast';

import { SystemMetrics } from '../../services/api';
import apiService from '../../services/api';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`admin-tabpanel-${index}`}
      aria-labelledby={`admin-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const AdminDashboard: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [loading, setLoading] = useState(false);
  const [settings, setSettings] = useState<any>({});
  const [users, setUsers] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [usageData, setUsageData] = useState<any[]>([]);

  useEffect(() => {
    loadMetrics();
    loadSettings();
    loadUsers();
    loadLogs();
    loadUsageData();
  }, []);

  const loadMetrics = async () => {
    setLoading(true);
    try {
      const response = await apiService.getSystemMetrics();
      setMetrics(response.data);
    } catch (error) {
      console.error('Failed to load metrics:', error);
      toast.error('Failed to load system metrics');
    } finally {
      setLoading(false);
    }
  };

  const loadSettings = async () => {
    try {
      const response = await apiService.getSystemSettings();
      setSettings(response.data);
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const loadUsers = async () => {
    try {
      const response = await apiService.getUsers();
      setUsers(response.data);
    } catch (error) {
      console.error('Failed to load users:', error);
    }
  };

  const loadLogs = async () => {
    try {
      const response = await apiService.getSystemLogs();
      setLogs(response.data);
    } catch (error) {
      console.error('Failed to load logs:', error);
    }
  };

  const loadUsageData = async () => {
    try {
      const response = await apiService.getUsageAnalytics();
      setUsageData(response.data.daily_usage || []);
    } catch (error) {
      console.error('Failed to load usage data:', error);
    }
  };

  const handleSaveSettings = async () => {
    try {
      await apiService.updateSystemSettings(settings);
      toast.success('Settings saved successfully');
    } catch (error) {
      console.error('Failed to save settings:', error);
      toast.error('Failed to save settings');
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'healthy':
      case 'online':
      case 'active': return 'success';
      case 'warning':
      case 'degraded': return 'warning';
      case 'error':
      case 'offline':
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8'];

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Admin Dashboard
      </Typography>

      <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)} sx={{ mb: 3 }}>
        <Tab label="Overview" icon={<DashboardIcon />} />
        <Tab label="Analytics" icon={<AnalyticsIcon />} />
        <Tab label="Users" icon={<UsersIcon />} />
        <Tab label="System" icon={<DatabaseIcon />} />
        <Tab label="Settings" icon={<SettingsIcon />} />
      </Tabs>

      <TabPanel value={tabValue} index={0}>
        {/* Overview Tab */}
        {loading ? (
          <LinearProgress />
        ) : metrics ? (
          <Grid container spacing={3}>
            {/* System Health Cards */}
            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    System Status
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Chip
                      label={metrics.system_status}
                      color={getStatusColor(metrics.system_status)}
                      icon={metrics.system_status === 'healthy' ? <SuccessIcon /> : <WarningIcon />}
                    />
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Active Users
                  </Typography>
                  <Typography variant="h4">
                    {metrics.active_users}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Last 24 hours
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Total Conversations
                  </Typography>
                  <Typography variant="h4">
                    {metrics.total_conversations}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    All time
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    API Calls Today
                  </Typography>
                  <Typography variant="h4">
                    {metrics.api_calls_today}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {metrics.api_calls_rate}/min avg
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            {/* Resource Usage */}
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Resource Usage
                  </Typography>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" gutterBottom>
                      CPU Usage: {metrics.cpu_usage}%
                    </Typography>
                    <LinearProgress 
                      variant="determinate" 
                      value={metrics.cpu_usage} 
                      color={metrics.cpu_usage > 80 ? 'error' : metrics.cpu_usage > 60 ? 'warning' : 'primary'}
                    />
                  </Box>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" gutterBottom>
                      Memory Usage: {metrics.memory_usage}%
                    </Typography>
                    <LinearProgress 
                      variant="determinate" 
                      value={metrics.memory_usage}
                      color={metrics.memory_usage > 80 ? 'error' : metrics.memory_usage > 60 ? 'warning' : 'primary'}
                    />
                  </Box>
                  <Box>
                    <Typography variant="body2" gutterBottom>
                      Disk Usage: {formatBytes(metrics.disk_used)} / {formatBytes(metrics.disk_total)}
                    </Typography>
                    <LinearProgress 
                      variant="determinate" 
                      value={(metrics.disk_used / metrics.disk_total) * 100}
                      color={(metrics.disk_used / metrics.disk_total) > 0.8 ? 'error' : 'primary'}
                    />
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Service Status
                  </Typography>
                  <Table size="small">
                    <TableBody>
                      {Object.entries(metrics.services || {}).map(([service, status]) => (
                        <TableRow key={service}>
                          <TableCell>{service}</TableCell>
                          <TableCell>
                            <Chip
                              label={status as string}
                              color={getStatusColor(status as string)}
                              size="small"
                            />
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </Grid>

            {/* Recent Activity */}
            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Recent System Logs
                  </Typography>
                  <TableContainer>
                    <Table>
                      <TableHead>
                        <TableRow>
                          <TableCell>Timestamp</TableCell>
                          <TableCell>Level</TableCell>
                          <TableCell>Service</TableCell>
                          <TableCell>Message</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {logs.slice(0, 10).map((log, index) => (
                          <TableRow key={index}>
                            <TableCell>
                              {format(new Date(log.timestamp), 'MMM d, HH:mm:ss')}
                            </TableCell>
                            <TableCell>
                              <Chip
                                label={log.level}
                                color={getStatusColor(log.level)}
                                size="small"
                              />
                            </TableCell>
                            <TableCell>{log.service}</TableCell>
                            <TableCell>{log.message}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        ) : (
          <Alert severity="error">Failed to load system metrics</Alert>
        )}
      </TabPanel>

      <TabPanel value={tabValue} index={1}>
        {/* Analytics Tab */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={8}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Usage Trends
                </Typography>
                <ResponsiveContainer width="100%" height={400}>
                  <LineChart data={usageData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="conversations" stroke="#1976d2" name="Conversations" />
                    <Line type="monotone" dataKey="api_calls" stroke="#4caf50" name="API Calls" />
                    <Line type="monotone" dataKey="active_users" stroke="#ff9800" name="Active Users" />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Assistant Usage
                </Typography>
                <ResponsiveContainer width="100%" height={400}>
                  <PieChart>
                    <Pie
                      data={[
                        { name: 'Legal', value: 40 },
                        { name: 'Medical', value: 35 },
                        { name: 'Financial', value: 25 },
                      ]}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {[
                        { name: 'Legal', value: 40 },
                        { name: 'Medical', value: 35 },
                        { name: 'Financial', value: 25 },
                      ].map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={2}>
        {/* Users Tab */}
        <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6">User Management</Typography>
          <Button variant="contained" startIcon={<RefreshIcon />} onClick={loadUsers}>
            Refresh
          </Button>
        </Box>

        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>ID</TableCell>
                <TableCell>Email</TableCell>
                <TableCell>Role</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Last Active</TableCell>
                <TableCell>Conversations</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {users.map((user) => (
                <TableRow key={user.id}>
                  <TableCell>{user.id}</TableCell>
                  <TableCell>{user.email}</TableCell>
                  <TableCell>
                    <Chip label={user.role} size="small" variant="outlined" />
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={user.status}
                      color={getStatusColor(user.status)}
                      size="small"
                    />
                  </TableCell>
                  <TableCell>
                    {user.last_active ? format(new Date(user.last_active), 'MMM d, HH:mm') : 'Never'}
                  </TableCell>
                  <TableCell>{user.conversation_count}</TableCell>
                  <TableCell>
                    <Button size="small">Edit</Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </TabPanel>

      <TabPanel value={tabValue} index={3}>
        {/* System Tab */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Database Status
                </Typography>
                <Table size="small">
                  <TableBody>
                    <TableRow>
                      <TableCell>PostgreSQL</TableCell>
                      <TableCell>
                        <Chip label="Connected" color="success" size="small" />
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Redis</TableCell>
                      <TableCell>
                        <Chip label="Connected" color="success" size="small" />
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Vector Store</TableCell>
                      <TableCell>
                        <Chip label="Connected" color="success" size="small" />
                      </TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  API Status
                </Typography>
                <Table size="small">
                  <TableBody>
                    <TableRow>
                      <TableCell>OpenAI API</TableCell>
                      <TableCell>
                        <Chip label="Active" color="success" size="small" />
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Anthropic API</TableCell>
                      <TableCell>
                        <Chip label="Active" color="success" size="small" />
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Embedding Service</TableCell>
                      <TableCell>
                        <Chip label="Active" color="success" size="small" />
                      </TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={4}>
        {/* Settings Tab */}
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  System Configuration
                </Typography>
                
                <Accordion>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Typography>API Settings</Typography>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Grid container spacing={2}>
                      <Grid item xs={12} md={6}>
                        <TextField
                          fullWidth
                          label="OpenAI API Key"
                          type="password"
                          value={settings.openai_api_key || ''}
                          onChange={(e) => setSettings({ ...settings, openai_api_key: e.target.value })}
                        />
                      </Grid>
                      <Grid item xs={12} md={6}>
                        <TextField
                          fullWidth
                          label="Anthropic API Key"
                          type="password"
                          value={settings.anthropic_api_key || ''}
                          onChange={(e) => setSettings({ ...settings, anthropic_api_key: e.target.value })}
                        />
                      </Grid>
                    </Grid>
                  </AccordionDetails>
                </Accordion>

                <Accordion>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Typography>Security Settings</Typography>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Grid container spacing={2}>
                      <Grid item xs={12}>
                        <FormControlLabel
                          control={
                            <Switch
                              checked={settings.require_authentication || false}
                              onChange={(e) => setSettings({ ...settings, require_authentication: e.target.checked })}
                            />
                          }
                          label="Require Authentication"
                        />
                      </Grid>
                      <Grid item xs={12}>
                        <FormControlLabel
                          control={
                            <Switch
                              checked={settings.enable_rate_limiting || false}
                              onChange={(e) => setSettings({ ...settings, enable_rate_limiting: e.target.checked })}
                            />
                          }
                          label="Enable Rate Limiting"
                        />
                      </Grid>
                    </Grid>
                  </AccordionDetails>
                </Accordion>

                <Accordion>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Typography>Performance Settings</Typography>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Grid container spacing={2}>
                      <Grid item xs={12} md={6}>
                        <TextField
                          fullWidth
                          label="Max Concurrent Requests"
                          type="number"
                          value={settings.max_concurrent_requests || 10}
                          onChange={(e) => setSettings({ ...settings, max_concurrent_requests: parseInt(e.target.value) })}
                        />
                      </Grid>
                      <Grid item xs={12} md={6}>
                        <TextField
                          fullWidth
                          label="Request Timeout (seconds)"
                          type="number"
                          value={settings.request_timeout || 30}
                          onChange={(e) => setSettings({ ...settings, request_timeout: parseInt(e.target.value) })}
                        />
                      </Grid>
                    </Grid>
                  </AccordionDetails>
                </Accordion>

                <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end' }}>
                  <Button
                    variant="contained"
                    startIcon={<SaveIcon />}
                    onClick={handleSaveSettings}
                  >
                    Save Settings
                  </Button>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>
    </Box>
  );
};

export default AdminDashboard;