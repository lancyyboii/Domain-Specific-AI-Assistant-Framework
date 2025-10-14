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
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Switch,
  FormControlLabel,
  Slider,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Chip,
  Alert,
  Divider,
} from '@mui/material';
import {
  Settings as SettingsIcon,
  Person as PersonIcon,
  Notifications as NotificationsIcon,
  Security as SecurityIcon,
  Palette as ThemeIcon,
  Assistant as AssistantIcon,
  ExpandMore as ExpandMoreIcon,
  Save as SaveIcon,
  Restore as RestoreIcon,
} from '@mui/icons-material';
import toast from 'react-hot-toast';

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
      id={`settings-tabpanel-${index}`}
      aria-labelledby={`settings-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const SettingsPage: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [settings, setSettings] = useState<any>({
    // User preferences
    theme: 'light',
    language: 'en',
    timezone: 'UTC',
    
    // Notification settings
    email_notifications: true,
    push_notifications: false,
    evaluation_alerts: true,
    system_alerts: true,
    
    // Assistant settings
    default_assistant: 'legal',
    response_length: 'medium',
    confidence_threshold: 0.7,
    citation_style: 'apa',
    hallucination_sensitivity: 'medium',
    
    // Privacy settings
    data_retention_days: 90,
    share_analytics: false,
    conversation_history: true,
    
    // Advanced settings
    streaming_responses: true,
    auto_save_conversations: true,
    show_confidence_scores: true,
    enable_feedback: true,
  });

  const [loading, setLoading] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    setLoading(true);
    try {
      const response = await apiService.getUserSettings();
      setSettings({ ...settings, ...response.data });
    } catch (error) {
      console.error('Failed to load settings:', error);
      toast.error('Failed to load settings');
    } finally {
      setLoading(false);
    }
  };

  const handleSettingChange = (key: string, value: any) => {
    setSettings({ ...settings, [key]: value });
    setHasChanges(true);
  };

  const handleSaveSettings = async () => {
    setLoading(true);
    try {
      await apiService.updateUserSettings(settings);
      toast.success('Settings saved successfully');
      setHasChanges(false);
    } catch (error) {
      console.error('Failed to save settings:', error);
      toast.error('Failed to save settings');
    } finally {
      setLoading(false);
    }
  };

  const handleResetSettings = async () => {
    try {
      await apiService.resetUserSettings();
      await loadSettings();
      toast.success('Settings reset to defaults');
      setHasChanges(false);
    } catch (error) {
      console.error('Failed to reset settings:', error);
      toast.error('Failed to reset settings');
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4">Settings</Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="outlined"
            startIcon={<RestoreIcon />}
            onClick={handleResetSettings}
            disabled={loading}
          >
            Reset to Defaults
          </Button>
          <Button
            variant="contained"
            startIcon={<SaveIcon />}
            onClick={handleSaveSettings}
            disabled={loading || !hasChanges}
          >
            Save Changes
          </Button>
        </Box>
      </Box>

      {hasChanges && (
        <Alert severity="info" sx={{ mb: 3 }}>
          You have unsaved changes. Don't forget to save your settings.
        </Alert>
      )}

      <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)} sx={{ mb: 3 }}>
        <Tab label="General" icon={<SettingsIcon />} />
        <Tab label="Assistant" icon={<AssistantIcon />} />
        <Tab label="Notifications" icon={<NotificationsIcon />} />
        <Tab label="Privacy" icon={<SecurityIcon />} />
        <Tab label="Advanced" icon={<ThemeIcon />} />
      </Tabs>

      <TabPanel value={tabValue} index={0}>
        {/* General Settings */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Appearance
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <FormControl fullWidth>
                      <InputLabel>Theme</InputLabel>
                      <Select
                        value={settings.theme}
                        onChange={(e) => handleSettingChange('theme', e.target.value)}
                        label="Theme"
                      >
                        <MenuItem value="light">Light</MenuItem>
                        <MenuItem value="dark">Dark</MenuItem>
                        <MenuItem value="auto">Auto</MenuItem>
                      </Select>
                    </FormControl>
                  </Grid>
                  <Grid item xs={12}>
                    <FormControl fullWidth>
                      <InputLabel>Language</InputLabel>
                      <Select
                        value={settings.language}
                        onChange={(e) => handleSettingChange('language', e.target.value)}
                        label="Language"
                      >
                        <MenuItem value="en">English</MenuItem>
                        <MenuItem value="es">Spanish</MenuItem>
                        <MenuItem value="fr">French</MenuItem>
                        <MenuItem value="de">German</MenuItem>
                      </Select>
                    </FormControl>
                  </Grid>
                  <Grid item xs={12}>
                    <FormControl fullWidth>
                      <InputLabel>Timezone</InputLabel>
                      <Select
                        value={settings.timezone}
                        onChange={(e) => handleSettingChange('timezone', e.target.value)}
                        label="Timezone"
                      >
                        <MenuItem value="UTC">UTC</MenuItem>
                        <MenuItem value="America/New_York">Eastern Time</MenuItem>
                        <MenuItem value="America/Chicago">Central Time</MenuItem>
                        <MenuItem value="America/Denver">Mountain Time</MenuItem>
                        <MenuItem value="America/Los_Angeles">Pacific Time</MenuItem>
                      </Select>
                    </FormControl>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  User Profile
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      label="Display Name"
                      value={settings.display_name || ''}
                      onChange={(e) => handleSettingChange('display_name', e.target.value)}
                    />
                  </Grid>
                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      label="Email"
                      type="email"
                      value={settings.email || ''}
                      onChange={(e) => handleSettingChange('email', e.target.value)}
                    />
                  </Grid>
                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      label="Organization"
                      value={settings.organization || ''}
                      onChange={(e) => handleSettingChange('organization', e.target.value)}
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={1}>
        {/* Assistant Settings */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Default Assistant
                </Typography>
                <FormControl fullWidth sx={{ mb: 2 }}>
                  <InputLabel>Assistant Type</InputLabel>
                  <Select
                    value={settings.default_assistant}
                    onChange={(e) => handleSettingChange('default_assistant', e.target.value)}
                    label="Assistant Type"
                  >
                    <MenuItem value="legal">Legal Assistant</MenuItem>
                    <MenuItem value="medical">Medical Assistant</MenuItem>
                    <MenuItem value="financial">Financial Assistant</MenuItem>
                  </Select>
                </FormControl>

                <Typography gutterBottom>Response Length</Typography>
                <FormControl fullWidth sx={{ mb: 2 }}>
                  <Select
                    value={settings.response_length}
                    onChange={(e) => handleSettingChange('response_length', e.target.value)}
                  >
                    <MenuItem value="short">Short</MenuItem>
                    <MenuItem value="medium">Medium</MenuItem>
                    <MenuItem value="long">Long</MenuItem>
                    <MenuItem value="detailed">Detailed</MenuItem>
                  </Select>
                </FormControl>

                <Typography gutterBottom>Citation Style</Typography>
                <FormControl fullWidth>
                  <Select
                    value={settings.citation_style}
                    onChange={(e) => handleSettingChange('citation_style', e.target.value)}
                  >
                    <MenuItem value="apa">APA</MenuItem>
                    <MenuItem value="mla">MLA</MenuItem>
                    <MenuItem value="chicago">Chicago</MenuItem>
                    <MenuItem value="harvard">Harvard</MenuItem>
                  </Select>
                </FormControl>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Quality Controls
                </Typography>
                
                <Typography gutterBottom>
                  Confidence Threshold: {(settings.confidence_threshold * 100).toFixed(0)}%
                </Typography>
                <Slider
                  value={settings.confidence_threshold}
                  onChange={(_, value) => handleSettingChange('confidence_threshold', value)}
                  min={0.1}
                  max={1.0}
                  step={0.1}
                  marks={[
                    { value: 0.1, label: '10%' },
                    { value: 0.5, label: '50%' },
                    { value: 0.9, label: '90%' },
                  ]}
                  sx={{ mb: 3 }}
                />

                <Typography gutterBottom>Hallucination Sensitivity</Typography>
                <FormControl fullWidth sx={{ mb: 2 }}>
                  <Select
                    value={settings.hallucination_sensitivity}
                    onChange={(e) => handleSettingChange('hallucination_sensitivity', e.target.value)}
                  >
                    <MenuItem value="low">Low</MenuItem>
                    <MenuItem value="medium">Medium</MenuItem>
                    <MenuItem value="high">High</MenuItem>
                    <MenuItem value="strict">Strict</MenuItem>
                  </Select>
                </FormControl>

                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.show_confidence_scores}
                      onChange={(e) => handleSettingChange('show_confidence_scores', e.target.checked)}
                    />
                  }
                  label="Show Confidence Scores"
                />
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={2}>
        {/* Notification Settings */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Notification Preferences
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.email_notifications}
                          onChange={(e) => handleSettingChange('email_notifications', e.target.checked)}
                        />
                      }
                      label="Email Notifications"
                    />
                  </Grid>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.push_notifications}
                          onChange={(e) => handleSettingChange('push_notifications', e.target.checked)}
                        />
                      }
                      label="Push Notifications"
                    />
                  </Grid>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.evaluation_alerts}
                          onChange={(e) => handleSettingChange('evaluation_alerts', e.target.checked)}
                        />
                      }
                      label="Evaluation Completion Alerts"
                    />
                  </Grid>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.system_alerts}
                          onChange={(e) => handleSettingChange('system_alerts', e.target.checked)}
                        />
                      }
                      label="System Status Alerts"
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Notification Schedule
                </Typography>
                <Alert severity="info">
                  Configure when you want to receive notifications to avoid interruptions during important work.
                </Alert>
                <Box sx={{ mt: 2 }}>
                  <Typography variant="body2" color="text.secondary">
                    Advanced notification scheduling will be available in a future update.
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={3}>
        {/* Privacy Settings */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Data & Privacy
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.conversation_history}
                          onChange={(e) => handleSettingChange('conversation_history', e.target.checked)}
                        />
                      }
                      label="Save Conversation History"
                    />
                    <Typography variant="body2" color="text.secondary">
                      Allow the system to save your conversations for future reference
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.share_analytics}
                          onChange={(e) => handleSettingChange('share_analytics', e.target.checked)}
                        />
                      }
                      label="Share Anonymous Analytics"
                    />
                    <Typography variant="body2" color="text.secondary">
                      Help improve the system by sharing anonymous usage data
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      label="Data Retention (days)"
                      type="number"
                      value={settings.data_retention_days}
                      onChange={(e) => handleSettingChange('data_retention_days', parseInt(e.target.value))}
                      inputProps={{ min: 1, max: 365 }}
                    />
                    <Typography variant="body2" color="text.secondary">
                      How long to keep your conversation data
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Data Export & Deletion
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <Button variant="outlined" fullWidth>
                      Export My Data
                    </Button>
                    <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                      Download all your conversation data and settings
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Button variant="outlined" color="error" fullWidth>
                      Delete All Data
                    </Button>
                    <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                      Permanently delete all your data from our systems
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={4}>
        {/* Advanced Settings */}
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Performance
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.streaming_responses}
                          onChange={(e) => handleSettingChange('streaming_responses', e.target.checked)}
                        />
                      }
                      label="Streaming Responses"
                    />
                    <Typography variant="body2" color="text.secondary">
                      Show responses as they are generated for faster perceived performance
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.auto_save_conversations}
                          onChange={(e) => handleSettingChange('auto_save_conversations', e.target.checked)}
                        />
                      }
                      label="Auto-save Conversations"
                    />
                    <Typography variant="body2" color="text.secondary">
                      Automatically save conversations as you chat
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Feedback & Evaluation
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={settings.enable_feedback}
                          onChange={(e) => handleSettingChange('enable_feedback', e.target.checked)}
                        />
                      }
                      label="Enable Feedback System"
                    />
                    <Typography variant="body2" color="text.secondary">
                      Show feedback buttons to help improve response quality
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Experimental Features
                </Typography>
                <Alert severity="warning" sx={{ mb: 2 }}>
                  These features are experimental and may not work as expected. Use with caution.
                </Alert>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <FormControlLabel
                      control={<Switch disabled />}
                      label="Advanced RAG (Coming Soon)"
                    />
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <FormControlLabel
                      control={<Switch disabled />}
                      label="Multi-modal Support (Coming Soon)"
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>
    </Box>
  );
};

export default SettingsPage;