import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  Avatar,
  Chip,
  IconButton,
  Collapse,
  Card,
  CardContent,
  Rating,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Tooltip,
  Badge,
} from '@mui/material';
import {
  Person as PersonIcon,
  SmartToy as BotIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  ThumbUp as ThumbUpIcon,
  ThumbDown as ThumbDownIcon,
  Source as SourceIcon,
  Security as SecurityIcon,
  Speed as SpeedIcon,
  Psychology as PsychologyIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { tomorrow } from 'react-syntax-highlighter/dist/esm/styles/prism';

import { Message, Source } from '../../services/api';
import apiService from '../../services/api';
import toast from 'react-hot-toast';

interface MessageListProps {
  messages: Message[];
  streamingMessage?: string;
  isLoading?: boolean;
}

interface MessageItemProps {
  message: Message;
  isStreaming?: boolean;
}

const ConfidenceIndicator: React.FC<{ confidence: number }> = ({ confidence }) => {
  const getConfidenceColor = (conf: number) => {
    if (conf >= 0.8) return 'success';
    if (conf >= 0.6) return 'warning';
    return 'error';
  };

  const getConfidenceLabel = (conf: number) => {
    if (conf >= 0.8) return 'High';
    if (conf >= 0.6) return 'Medium';
    return 'Low';
  };

  return (
    <Tooltip title={`Confidence: ${(confidence * 100).toFixed(1)}%`}>
      <Chip
        size="small"
        label={getConfidenceLabel(confidence)}
        color={getConfidenceColor(confidence)}
        variant="outlined"
        className={`confidence-indicator confidence-${getConfidenceLabel(confidence).toLowerCase()}`}
      />
    </Tooltip>
  );
};

const SourcesList: React.FC<{ sources: Source[] }> = ({ sources }) => {
  const [expanded, setExpanded] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <Box sx={{ mt: 2 }}>
      <Button
        size="small"
        startIcon={<SourceIcon />}
        endIcon={expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        onClick={() => setExpanded(!expanded)}
        sx={{ mb: 1 }}
      >
        Sources ({sources.length})
      </Button>
      <Collapse in={expanded}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          {sources.map((source, index) => (
            <Card key={index} variant="outlined" sx={{ bgcolor: 'background.paper' }}>
              <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1 }}>
                  <Typography variant="subtitle2" fontWeight="bold">
                    {source.title}
                  </Typography>
                  <Chip
                    size="small"
                    label={`${(source.relevance_score * 100).toFixed(0)}%`}
                    color="primary"
                    variant="outlined"
                  />
                </Box>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                  {source.content.substring(0, 200)}...
                </Typography>
                {source.page && (
                  <Typography variant="caption" color="text.secondary">
                    Page {source.page}
                  </Typography>
                )}
                {source.url && (
                  <Typography variant="caption" color="primary" sx={{ ml: 1 }}>
                    <a href={source.url} target="_blank" rel="noopener noreferrer" className="citation-link">
                      View Source
                    </a>
                  </Typography>
                )}
              </CardContent>
            </Card>
          ))}
        </Box>
      </Collapse>
    </Box>
  );
};

const EvaluationMetrics: React.FC<{ metrics: any }> = ({ metrics }) => {
  const [expanded, setExpanded] = useState(false);

  if (!metrics) return null;

  const getGradeColor = (grade: string) => {
    switch (grade.toLowerCase()) {
      case 'a': return 'success';
      case 'b': return 'info';
      case 'c': return 'warning';
      case 'd':
      case 'f': return 'error';
      default: return 'default';
    }
  };

  return (
    <Box sx={{ mt: 2 }}>
      <Button
        size="small"
        startIcon={<PsychologyIcon />}
        endIcon={expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        onClick={() => setExpanded(!expanded)}
        sx={{ mb: 1 }}
      >
        Quality Metrics
        <Chip
          size="small"
          label={metrics.grade}
          color={getGradeColor(metrics.grade)}
          sx={{ ml: 1 }}
        />
      </Button>
      <Collapse in={expanded}>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 1 }}>
          <Box>
            <Typography variant="caption" color="text.secondary">Faithfulness</Typography>
            <Rating value={metrics.faithfulness} readOnly size="small" precision={0.1} />
          </Box>
          <Box>
            <Typography variant="caption" color="text.secondary">Relevancy</Typography>
            <Rating value={metrics.answer_relevancy} readOnly size="small" precision={0.1} />
          </Box>
          <Box>
            <Typography variant="caption" color="text.secondary">Context Precision</Typography>
            <Rating value={metrics.context_precision} readOnly size="small" precision={0.1} />
          </Box>
          <Box>
            <Typography variant="caption" color="text.secondary">Context Recall</Typography>
            <Rating value={metrics.context_recall} readOnly size="small" precision={0.1} />
          </Box>
          <Box>
            <Typography variant="caption" color="text.secondary">Overall Score</Typography>
            <Typography variant="body2" fontWeight="bold">
              {(metrics.overall_score * 100).toFixed(1)}%
            </Typography>
          </Box>
          <Box>
            <Typography variant="caption" color="text.secondary">Hallucination Rate</Typography>
            <Typography variant="body2" color={metrics.hallucination_rate > 0.3 ? 'error.main' : 'success.main'}>
              {(metrics.hallucination_rate * 100).toFixed(1)}%
            </Typography>
          </Box>
        </Box>
      </Collapse>
    </Box>
  );
};

const FeedbackDialog: React.FC<{
  open: boolean;
  onClose: () => void;
  messageId: string;
}> = ({ open, onClose, messageId }) => {
  const [rating, setRating] = useState<number | null>(null);
  const [feedback, setFeedback] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (!rating) return;

    setSubmitting(true);
    try {
      await apiService.submitFeedback(messageId, rating, feedback);
      toast.success('Feedback submitted successfully');
      onClose();
      setRating(null);
      setFeedback('');
    } catch (error) {
      console.error('Failed to submit feedback:', error);
      toast.error('Failed to submit feedback');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Provide Feedback</DialogTitle>
      <DialogContent>
        <Box sx={{ mb: 3 }}>
          <Typography variant="body2" gutterBottom>
            How would you rate this response?
          </Typography>
          <Rating
            value={rating}
            onChange={(_, newValue) => setRating(newValue)}
            size="large"
          />
        </Box>
        <TextField
          fullWidth
          multiline
          rows={4}
          label="Additional feedback (optional)"
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          placeholder="Tell us what you liked or how we can improve..."
        />
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button
          onClick={handleSubmit}
          disabled={!rating || submitting}
          variant="contained"
        >
          Submit
        </Button>
      </DialogActions>
    </Dialog>
  );
};

const MessageItem: React.FC<MessageItemProps> = ({ message, isStreaming = false }) => {
  const [feedbackOpen, setFeedbackOpen] = useState(false);
  const isUser = message.role === 'user';

  return (
    <Box
      sx={{
        display: 'flex',
        justifyContent: isUser ? 'flex-end' : 'flex-start',
        mb: 2,
      }}
    >
      <Box
        sx={{
          display: 'flex',
          flexDirection: isUser ? 'row-reverse' : 'row',
          alignItems: 'flex-start',
          gap: 1,
          maxWidth: '80%',
        }}
      >
        <Avatar
          sx={{
            bgcolor: isUser ? 'primary.main' : 'secondary.main',
            width: 32,
            height: 32,
          }}
        >
          {isUser ? <PersonIcon /> : <BotIcon />}
        </Avatar>

        <Paper
          elevation={1}
          sx={{
            p: 2,
            bgcolor: isUser ? 'primary.main' : 'background.paper',
            color: isUser ? 'primary.contrastText' : 'text.primary',
            borderRadius: 2,
            borderTopLeftRadius: isUser ? 2 : 0.5,
            borderTopRightRadius: isUser ? 0.5 : 2,
          }}
        >
          <Box className="message-content">
            {isUser ? (
              <Typography variant="body1">{message.content}</Typography>
            ) : (
              <ReactMarkdown
                components={{
                  code({ node, inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '');
                    return !inline && match ? (
                      <SyntaxHighlighter
                        style={tomorrow as any}
                        language={match[1]}
                        PreTag="div"
                        {...props}
                      >
                        {String(children).replace(/\n$/, '')}
                      </SyntaxHighlighter>
                    ) : (
                      <code className={className} {...props}>
                        {children}
                      </code>
                    );
                  },
                }}
              >
                {message.content}
              </ReactMarkdown>
            )}
          </Box>

          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 1 }}>
            <Typography variant="caption" color={isUser ? 'primary.contrastText' : 'text.secondary'}>
              {format(new Date(message.timestamp), 'HH:mm')}
            </Typography>

            {!isUser && (
              <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                {message.metadata?.confidence && (
                  <ConfidenceIndicator confidence={message.metadata.confidence} />
                )}
                
                {message.metadata?.hallucination_score !== undefined && (
                  <Tooltip title={`Hallucination Risk: ${(message.metadata.hallucination_score * 100).toFixed(1)}%`}>
                    <Badge
                      badgeContent={message.metadata.hallucination_score > 0.3 ? '!' : null}
                      color="error"
                    >
                      <SecurityIcon
                        fontSize="small"
                        color={message.metadata.hallucination_score > 0.3 ? 'error' : 'success'}
                      />
                    </Badge>
                  </Tooltip>
                )}

                <IconButton
                  size="small"
                  onClick={() => setFeedbackOpen(true)}
                  sx={{ color: 'text.secondary' }}
                >
                  <ThumbUpIcon fontSize="small" />
                </IconButton>
              </Box>
            )}
          </Box>

          {!isUser && message.metadata?.sources && (
            <SourcesList sources={message.metadata.sources} />
          )}

          {!isUser && message.metadata?.evaluation_metrics && (
            <EvaluationMetrics metrics={message.metadata.evaluation_metrics} />
          )}
        </Paper>
      </Box>

      <FeedbackDialog
        open={feedbackOpen}
        onClose={() => setFeedbackOpen(false)}
        messageId={message.id}
      />
    </Box>
  );
};

const TypingIndicator: React.FC = () => (
  <Box
    sx={{
      display: 'flex',
      justifyContent: 'flex-start',
      mb: 2,
    }}
  >
    <Box sx={{ display: 'flex', alignItems: 'flex-start', gap: 1 }}>
      <Avatar sx={{ bgcolor: 'secondary.main', width: 32, height: 32 }}>
        <BotIcon />
      </Avatar>
      <Paper
        elevation={1}
        sx={{
          p: 2,
          bgcolor: 'background.paper',
          borderRadius: 2,
          borderTopLeftRadius: 0.5,
        }}
      >
        <Box className="typing-indicator">
          <div className="typing-dot" />
          <div className="typing-dot" />
          <div className="typing-dot" />
        </Box>
      </Paper>
    </Box>
  </Box>
);

const MessageList: React.FC<MessageListProps> = ({
  messages,
  streamingMessage,
  isLoading,
}) => {
  return (
    <Box>
      {messages.map((message) => (
        <MessageItem key={message.id} message={message} />
      ))}
      
      {streamingMessage && (
        <MessageItem
          message={{
            id: 'streaming',
            role: 'assistant',
            content: streamingMessage,
            timestamp: new Date().toISOString(),
          }}
          isStreaming
        />
      )}
      
      {isLoading && !streamingMessage && <TypingIndicator />}
    </Box>
  );
};

export default MessageList;