import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  IconButton,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Chip,
  Alert,
  CircularProgress,
  Tooltip,
  Fab,
} from '@mui/material';
import {
  Send as SendIcon,
  Clear as ClearIcon,
  History as HistoryIcon,
  Add as AddIcon,
} from '@mui/icons-material';
import { useParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import toast from 'react-hot-toast';

import MessageList from './MessageList';
import ConversationSidebar from './ConversationSidebar';
import AssistantSelector from './AssistantSelector';
import { apiService, Message, Conversation, Assistant } from '../../services/api';

const ChatInterface: React.FC = () => {
  const { assistantType } = useParams<{ assistantType?: string }>();
  const navigate = useNavigate();
  
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentAssistant, setCurrentAssistant] = useState<string>(assistantType || 'legal');
  const [currentConversation, setCurrentConversation] = useState<string | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [assistants, setAssistants] = useState<Assistant[]>([]);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [streamingMessage, setStreamingMessage] = useState<string>('');
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const socketRef = useRef<any>(null);

  useEffect(() => {
    loadAssistants();
    loadConversations();
    
    // Initialize socket connection
    socketRef.current = apiService.connectSocket();
    
    socketRef.current.on('message_chunk', (data: { chunk: string; message_id: string }) => {
      setStreamingMessage(prev => prev + data.chunk);
    });
    
    socketRef.current.on('message_complete', (data: { message: Message }) => {
      setMessages(prev => [...prev, data.message]);
      setStreamingMessage('');
      setIsLoading(false);
    });
    
    socketRef.current.on('error', (error: any) => {
      console.error('Socket error:', error);
      toast.error('Connection error occurred');
      setIsLoading(false);
      setStreamingMessage('');
    });

    return () => {
      if (socketRef.current) {
        socketRef.current.disconnect();
      }
    };
  }, []);

  useEffect(() => {
    if (assistantType && assistantType !== currentAssistant) {
      setCurrentAssistant(assistantType);
      loadConversations(assistantType);
    }
  }, [assistantType]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadAssistants = async () => {
    try {
      const response = await apiService.getAssistants();
      setAssistants(response.data);
    } catch (error) {
      console.error('Failed to load assistants:', error);
      toast.error('Failed to load assistants');
    }
  };

  const loadConversations = async (assistantType?: string) => {
    try {
      const response = await apiService.getConversations(assistantType);
      setConversations(response.data);
    } catch (error) {
      console.error('Failed to load conversations:', error);
      toast.error('Failed to load conversations');
    }
  };

  const loadConversationHistory = async (conversationId: string) => {
    try {
      const response = await apiService.getConversationHistory(conversationId);
      setMessages(response.data);
      setCurrentConversation(conversationId);
    } catch (error) {
      console.error('Failed to load conversation history:', error);
      toast.error('Failed to load conversation history');
    }
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      // Join the conversation room for streaming
      if (socketRef.current) {
        socketRef.current.emit('join_conversation', {
          conversation_id: currentConversation,
          assistant_type: currentAssistant,
        });
      }

      const response = await apiService.sendMessage(
        inputMessage,
        currentAssistant,
        currentConversation || undefined
      );

      if (!currentConversation) {
        setCurrentConversation(response.data.conversation_id);
        loadConversations(currentAssistant);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      toast.error('Failed to send message');
      setIsLoading(false);
    }
  };

  const handleAssistantChange = (assistantType: string) => {
    setCurrentAssistant(assistantType);
    navigate(`/chat/${assistantType}`);
    setMessages([]);
    setCurrentConversation(null);
    loadConversations(assistantType);
  };

  const handleNewConversation = () => {
    setMessages([]);
    setCurrentConversation(null);
    setStreamingMessage('');
  };

  const handleDeleteConversation = async (conversationId: string) => {
    try {
      await apiService.deleteConversation(conversationId);
      loadConversations(currentAssistant);
      if (currentConversation === conversationId) {
        handleNewConversation();
      }
      toast.success('Conversation deleted');
    } catch (error) {
      console.error('Failed to delete conversation:', error);
      toast.error('Failed to delete conversation');
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  const currentAssistantData = assistants.find(a => a.type === currentAssistant);

  return (
    <Box sx={{ display: 'flex', height: '100%' }}>
      {/* Conversation Sidebar */}
      <ConversationSidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        conversations={conversations}
        currentConversation={currentConversation}
        onSelectConversation={loadConversationHistory}
        onDeleteConversation={handleDeleteConversation}
        onNewConversation={handleNewConversation}
      />

      {/* Main Chat Area */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        {/* Header */}
        <Paper
          elevation={1}
          sx={{
            p: 2,
            borderRadius: 0,
            borderBottom: 1,
            borderColor: 'divider',
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <IconButton onClick={() => setSidebarOpen(true)}>
              <HistoryIcon />
            </IconButton>
            
            <AssistantSelector
              assistants={assistants}
              currentAssistant={currentAssistant}
              onAssistantChange={handleAssistantChange}
            />

            {currentAssistantData && (
              <Box sx={{ flex: 1 }}>
                <Typography variant="h6" component="div">
                  {currentAssistantData.name}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {currentAssistantData.description}
                </Typography>
              </Box>
            )}

            <Tooltip title="New Conversation">
              <IconButton onClick={handleNewConversation}>
                <AddIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Paper>

        {/* Messages Area */}
        <Box
          sx={{
            flex: 1,
            overflow: 'auto',
            p: 2,
            backgroundColor: 'background.default',
          }}
          className="scrollbar-thin"
        >
          {messages.length === 0 && !streamingMessage && (
            <Box
              sx={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                height: '100%',
                textAlign: 'center',
              }}
            >
              <Typography variant="h5" gutterBottom color="text.secondary">
                Welcome to {currentAssistantData?.name || 'AI Assistant'}
              </Typography>
              <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
                {currentAssistantData?.description || 'Start a conversation by typing a message below.'}
              </Typography>
              
              {currentAssistantData?.capabilities && (
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, justifyContent: 'center' }}>
                  {currentAssistantData.capabilities.slice(0, 5).map((capability, index) => (
                    <Chip
                      key={index}
                      label={capability}
                      variant="outlined"
                      size="small"
                    />
                  ))}
                </Box>
              )}
            </Box>
          )}

          <MessageList
            messages={messages}
            streamingMessage={streamingMessage}
            isLoading={isLoading}
          />
          <div ref={messagesEndRef} />
        </Box>

        {/* Input Area */}
        <Paper
          elevation={3}
          sx={{
            p: 2,
            borderRadius: 0,
            borderTop: 1,
            borderColor: 'divider',
          }}
        >
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-end' }}>
            <TextField
              fullWidth
              multiline
              maxRows={4}
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={`Ask ${currentAssistantData?.name || 'the assistant'} anything...`}
              disabled={isLoading}
              variant="outlined"
              size="small"
              sx={{
                '& .MuiOutlinedInput-root': {
                  borderRadius: 2,
                },
              }}
            />
            <IconButton
              onClick={handleSendMessage}
              disabled={!inputMessage.trim() || isLoading}
              color="primary"
              sx={{
                bgcolor: 'primary.main',
                color: 'white',
                '&:hover': {
                  bgcolor: 'primary.dark',
                },
                '&:disabled': {
                  bgcolor: 'action.disabled',
                },
              }}
            >
              {isLoading ? (
                <CircularProgress size={20} color="inherit" />
              ) : (
                <SendIcon />
              )}
            </IconButton>
          </Box>
          
          {inputMessage.length > 0 && (
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ mt: 1, display: 'block' }}
            >
              Press Enter to send, Shift+Enter for new line
            </Typography>
          )}
        </Paper>
      </Box>
    </Box>
  );
};

export default ChatInterface;