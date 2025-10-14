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
} from '@mui/material';
import {
  Assessment as MetricsIcon,
  PlayArrow as RunIcon,
  History as HistoryIcon,
  Compare as CompareIcon,
  TrendingUp as TrendIcon,
  Warning as WarningIcon,
  CheckCircle as SuccessIcon,
} from '@mui/icons-material';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { format } from 'date-fns';
import toast from 'react-hot-toast';

import { Evaluation, EvaluationMetrics } from '../../services/api';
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
      id={`evaluation-tabpanel-${index}`}
      aria-labelledby={`evaluation-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const EvaluationDashboard: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [evaluations, setEvaluations] = useState<Evaluation[]>([]);
  const [loading, setLoading] = useState(false);
  const [runDialogOpen, setRunDialogOpen] = useState(false);
  const [abTestDialogOpen, setAbTestDialogOpen] = useState(false);
  const [selectedEvaluation, setSelectedEvaluation] = useState<Evaluation | null>(null);
  const [metrics, setMetrics] = useState<any>(null);
  const [trends, setTrends] = useState<{
    score_trend: Array<{ date: string; avg_score: number }>;
    volume_trend: Array<{ date: string; count: number }>;
    assistant_trends: Record<string, Array<{ date: string; avg_score: number }>>;
  } | null>(null);

  // Form states
  const [evaluationType, setEvaluationType] = useState('benchmark');
  const [assistantType, setAssistantType] = useState('legal');
  const [testCases, setTestCases] = useState(10);
  const [abTestConfig, setAbTestConfig] = useState({
    name: 'A/B Test',
    description: 'Comparing two assistant variants',
    assistant_a: '',
    assistant_b: '',
    test_cases: [],
  });

  useEffect(() => {
    loadEvaluations();
    loadMetrics();
    loadTrends();
  }, []);

  const loadEvaluations = async () => {
    setLoading(true);
    try {
      const response = await apiService.getEvaluations();
      setEvaluations(response.data);
    } catch (error) {
      console.error('Failed to load evaluations:', error);
      toast.error('Failed to load evaluations');
    } finally {
      setLoading(false);
    }
  };

  const loadMetrics = async () => {
    try {
      const response = await apiService.getEvaluationMetrics();
      setMetrics(response.data);
    } catch (error) {
      console.error('Failed to load metrics:', error);
    }
  };

  const loadTrends = async () => {
    try {
      const response = await apiService.getEvaluationTrends();
      setTrends(response.data);
    } catch (error) {
      console.error('Failed to load trends:', error);
    }
  };

  const handleRunEvaluation = async () => {
    try {
      const response = await apiService.runEvaluation({
        type: evaluationType,
        assistant_type: assistantType,
        test_cases: testCases,
      });
      toast.success('Evaluation started successfully');
      setRunDialogOpen(false);
      loadEvaluations();
    } catch (error) {
      console.error('Failed to run evaluation:', error);
      toast.error('Failed to run evaluation');
    }
  };

  const handleRunAbTest = async () => {
    try {
      const response = await apiService.runAbTest(abTestConfig);
      toast.success('A/B test started successfully');
      setAbTestDialogOpen(false);
      loadEvaluations();
    } catch (error) {
      console.error('Failed to run A/B test:', error);
      toast.error('Failed to run A/B test');
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'running': return 'warning';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  const getGradeColor = (grade: string) => {
    switch (grade) {
      case 'A': return '#4caf50';
      case 'B': return '#8bc34a';
      case 'C': return '#ff9800';
      case 'D': return '#f44336';
      case 'F': return '#d32f2f';
      default: return '#9e9e9e';
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Evaluation Dashboard
      </Typography>

      <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)} sx={{ mb: 3 }}>
        <Tab label="Overview" icon={<MetricsIcon />} />
        <Tab label="Evaluations" icon={<HistoryIcon />} />
        <Tab label="Trends" icon={<TrendIcon />} />
        <Tab label="A/B Testing" icon={<CompareIcon />} />
      </Tabs>

      <TabPanel value={tabValue} index={0}>
        {/* Overview Tab */}
        {metrics && (
          <Grid container spacing={3}>
            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Average Score
                  </Typography>
                  <Typography variant="h4">
                    {(metrics.average_score * 100).toFixed(1)}%
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Across all evaluations
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Average Grade
                  </Typography>
                  <Typography variant="h4" sx={{ color: getGradeColor(metrics.average_grade) }}>
                    {metrics.average_grade}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Overall performance
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Hallucination Rate
                  </Typography>
                  <Typography variant="h4" color={metrics.hallucination_rate > 0.1 ? 'error' : 'success'}>
                    {(metrics.hallucination_rate * 100).toFixed(1)}%
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Detected hallucinations
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={6} lg={3}>
              <Card>
                <CardContent>
                  <Typography color="textSecondary" gutterBottom>
                    Total Evaluations
                  </Typography>
                  <Typography variant="h4">
                    {metrics.total_evaluations}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Completed runs
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            {/* Metrics Breakdown */}
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Metrics Breakdown
                  </Typography>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={[
                      { name: 'Faithfulness', value: metrics.faithfulness * 100 },
                      { name: 'Relevancy', value: metrics.answer_relevancy * 100 },
                      { name: 'Precision', value: metrics.context_precision * 100 },
                      { name: 'Recall', value: metrics.context_recall * 100 },
                      { name: 'Quality', value: metrics.response_quality * 100 },
                    ]}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="value" fill="#1976d2" />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Performance by Assistant Type
                  </Typography>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={metrics.by_assistant_type || []}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="type" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="score" fill="#4caf50" />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}
      </TabPanel>

      <TabPanel value={tabValue} index={1}>
        {/* Evaluations Tab */}
        <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6">Evaluation History</Typography>
          <Button
            variant="contained"
            startIcon={<RunIcon />}
            onClick={() => setRunDialogOpen(true)}
          >
            Run Evaluation
          </Button>
        </Box>

        {loading ? (
          <LinearProgress />
        ) : (
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Assistant</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Score</TableCell>
                  <TableCell>Grade</TableCell>
                  <TableCell>Test Cases</TableCell>
                  <TableCell>Started</TableCell>
                  <TableCell>Duration</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {evaluations.map((evaluation) => (
                  <TableRow key={evaluation.id}>
                    <TableCell>{evaluation.id.slice(0, 8)}</TableCell>
                    <TableCell>
                      <Chip label={evaluation.type} size="small" variant="outlined" />
                    </TableCell>
                    <TableCell>{evaluation.assistant_type}</TableCell>
                    <TableCell>
                      <Chip
                        label={evaluation.status}
                        color={getStatusColor(evaluation.status)}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      {evaluation.avg_score ? 
                        `${(evaluation.avg_score * 100).toFixed(1)}%` : 
                        '-'
                      }
                    </TableCell>
                    <TableCell>
                      {evaluation.grade && (
                        <Typography
                          variant="body2"
                          fontWeight="bold"
                          sx={{ color: getGradeColor(evaluation.grade) }}
                        >
                          {evaluation.grade}
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>{evaluation.test_case_count}</TableCell>
                    <TableCell>
                      {format(new Date(evaluation.created_at), 'MMM d, HH:mm')}
                    </TableCell>
                    <TableCell>
                      {evaluation.completed_at ? 
                        `${Math.round((new Date(evaluation.completed_at).getTime() - new Date(evaluation.created_at).getTime()) / 1000)}s` :
                        '-'
                      }
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </TabPanel>

      <TabPanel value={tabValue} index={2}>
        {/* Trends Tab */}
        <Typography variant="h6" gutterBottom>
          Performance Trends
        </Typography>
        
        {trends && trends.score_trend.length > 0 ? (
          <Card>
            <CardContent>
              <ResponsiveContainer width="100%" height={400}>
                <LineChart data={trends.score_trend}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="avg_score" stroke="#1976d2" name="Average Score" />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        ) : (
          <Alert severity="info">
            No trend data available yet. Run some evaluations to see performance trends.
          </Alert>
        )}
      </TabPanel>

      <TabPanel value={tabValue} index={3}>
        {/* A/B Testing Tab */}
        <Box sx={{ mb: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6">A/B Testing</Typography>
          <Button
            variant="contained"
            startIcon={<CompareIcon />}
            onClick={() => setAbTestDialogOpen(true)}
          >
            Run A/B Test
          </Button>
        </Box>

        <Alert severity="info" sx={{ mb: 3 }}>
          A/B testing allows you to compare the performance of different assistant configurations,
          prompts, or models to determine which performs better.
        </Alert>

        {/* A/B Test Results would go here */}
        <Typography variant="body1" color="text.secondary">
          A/B test results will be displayed here once tests are completed.
        </Typography>
      </TabPanel>

      {/* Run Evaluation Dialog */}
      <Dialog open={runDialogOpen} onClose={() => setRunDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Run Evaluation</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>Evaluation Type</InputLabel>
                <Select
                  value={evaluationType}
                  onChange={(e) => setEvaluationType(e.target.value)}
                  label="Evaluation Type"
                >
                  <MenuItem value="benchmark">Benchmark</MenuItem>
                  <MenuItem value="custom">Custom</MenuItem>
                  <MenuItem value="regression">Regression</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>Assistant Type</InputLabel>
                <Select
                  value={assistantType}
                  onChange={(e) => setAssistantType(e.target.value)}
                  label="Assistant Type"
                >
                  <MenuItem value="legal">Legal</MenuItem>
                  <MenuItem value="medical">Medical</MenuItem>
                  <MenuItem value="financial">Financial</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Number of Test Cases"
                type="number"
                value={testCases}
                onChange={(e) => setTestCases(parseInt(e.target.value))}
                inputProps={{ min: 1, max: 100 }}
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRunDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleRunEvaluation} variant="contained">
            Run Evaluation
          </Button>
        </DialogActions>
      </Dialog>

      {/* A/B Test Dialog */}
      <Dialog open={abTestDialogOpen} onClose={() => setAbTestDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Run A/B Test</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Assistant A"
                value={abTestConfig.assistant_a}
                onChange={(e) => setAbTestConfig({ ...abTestConfig, assistant_a: e.target.value })}
                placeholder="e.g., legal"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Assistant B"
                value={abTestConfig.assistant_b}
                onChange={(e) => setAbTestConfig({ ...abTestConfig, assistant_b: e.target.value })}
                placeholder="e.g., medical"
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Test Name"
                value={abTestConfig.name}
                onChange={(e) => setAbTestConfig({ ...abTestConfig, name: e.target.value })}
                placeholder="A/B Test Name"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAbTestDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleRunAbTest} variant="contained">
            Run A/B Test
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default EvaluationDashboard;