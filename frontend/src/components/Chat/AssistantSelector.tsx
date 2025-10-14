import React, { useState } from 'react';
import {
  FormControl,
  Select,
  MenuItem,
  Box,
  Typography,
  Avatar,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  ListItemButton,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  Gavel as LegalIcon,
  LocalHospital as MedicalIcon,
  TrendingUp as FinancialIcon,
  Info as InfoIcon,
  Close as CloseIcon,
} from '@mui/icons-material';
import { Assistant } from '../../services/api';

interface AssistantSelectorProps {
  assistants: Assistant[];
  currentAssistant: string;
  onAssistantChange: (assistantType: string) => void;
}

const getAssistantIcon = (type: string) => {
  switch (type) {
    case 'legal':
      return <LegalIcon />;
    case 'medical':
      return <MedicalIcon />;
    case 'financial':
      return <FinancialIcon />;
    default:
      return <LegalIcon />;
  }
};

const getAssistantColor = (type: string) => {
  switch (type) {
    case 'legal':
      return '#1976d2';
    case 'medical':
      return '#d32f2f';
    case 'financial':
      return '#388e3c';
    default:
      return '#1976d2';
  }
};

const AssistantSelector: React.FC<AssistantSelectorProps> = ({
  assistants,
  currentAssistant,
  onAssistantChange,
}) => {
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [selectedAssistant, setSelectedAssistant] = useState<Assistant | null>(null);

  const currentAssistantData = assistants.find(a => a.type === currentAssistant);

  const handleAssistantSelect = (assistantType: string) => {
    onAssistantChange(assistantType);
    setDetailsOpen(false);
  };

  const handleShowDetails = (assistant: Assistant) => {
    setSelectedAssistant(assistant);
    setDetailsOpen(true);
  };

  return (
    <>
      <FormControl size="small" sx={{ minWidth: 200 }}>
        <Select
          value={currentAssistant}
          onChange={(e) => onAssistantChange(e.target.value)}
          displayEmpty
          renderValue={(value) => {
            const assistant = assistants.find(a => a.type === value);
            if (!assistant) return 'Select Assistant';
            
            return (
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Avatar
                  sx={{
                    width: 24,
                    height: 24,
                    bgcolor: getAssistantColor(assistant.type),
                  }}
                >
                  {getAssistantIcon(assistant.type)}
                </Avatar>
                <Typography variant="body2">{assistant.name}</Typography>
              </Box>
            );
          }}
        >
          {assistants.map((assistant) => (
            <MenuItem key={assistant.type} value={assistant.type}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '100%' }}>
                <Avatar
                  sx={{
                    width: 32,
                    height: 32,
                    bgcolor: getAssistantColor(assistant.type),
                  }}
                >
                  {getAssistantIcon(assistant.type)}
                </Avatar>
                <Box sx={{ flex: 1 }}>
                  <Typography variant="body2" fontWeight="medium">
                    {assistant.name}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {assistant.description}
                  </Typography>
                </Box>
                <Tooltip title="View Details">
                  <IconButton
                    size="small"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleShowDetails(assistant);
                    }}
                  >
                    <InfoIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      <Dialog
        open={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="h6">Choose Your AI Assistant</Typography>
            <IconButton onClick={() => setDetailsOpen(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          <List>
            {assistants.map((assistant) => (
              <ListItem key={assistant.type} disablePadding>
                <ListItemButton
                  onClick={() => handleAssistantSelect(assistant.type)}
                  selected={assistant.type === currentAssistant}
                  sx={{
                    borderRadius: 2,
                    mb: 1,
                    border: 1,
                    borderColor: assistant.type === currentAssistant ? 'primary.main' : 'divider',
                    '&.Mui-selected': {
                      bgcolor: 'primary.main',
                      color: 'primary.contrastText',
                      '&:hover': {
                        bgcolor: 'primary.dark',
                      },
                    },
                  }}
                >
                  <ListItemAvatar>
                    <Avatar
                      sx={{
                        width: 48,
                        height: 48,
                        bgcolor: getAssistantColor(assistant.type),
                      }}
                    >
                      {getAssistantIcon(assistant.type)}
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={
                      <Typography variant="h6" gutterBottom>
                        {assistant.name}
                      </Typography>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" paragraph>
                          {assistant.description}
                        </Typography>
                        
                        {assistant.capabilities && assistant.capabilities.length > 0 && (
                          <Box sx={{ mb: 2 }}>
                            <Typography variant="subtitle2" gutterBottom>
                              Capabilities:
                            </Typography>
                            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                              {assistant.capabilities.slice(0, 6).map((capability, index) => (
                                <Chip
                                  key={index}
                                  label={capability}
                                  size="small"
                                  variant="outlined"
                                  sx={{
                                    fontSize: '0.7rem',
                                    height: 24,
                                  }}
                                />
                              ))}
                              {assistant.capabilities.length > 6 && (
                                <Chip
                                  label={`+${assistant.capabilities.length - 6} more`}
                                  size="small"
                                  variant="outlined"
                                  sx={{
                                    fontSize: '0.7rem',
                                    height: 24,
                                  }}
                                />
                              )}
                            </Box>
                          </Box>
                        )}

                        {assistant.example_queries && assistant.example_queries.length > 0 && (
                          <Box>
                            <Typography variant="subtitle2" gutterBottom>
                              Example Questions:
                            </Typography>
                            <Box component="ul" sx={{ pl: 2, m: 0 }}>
                              {assistant.example_queries.slice(0, 3).map((query, index) => (
                                <Typography
                                  key={index}
                                  component="li"
                                  variant="caption"
                                  color="text.secondary"
                                  sx={{ mb: 0.5 }}
                                >
                                  {query}
                                </Typography>
                              ))}
                            </Box>
                          </Box>
                        )}
                      </Box>
                    }
                  />
                </ListItemButton>
              </ListItem>
            ))}
          </List>
        </DialogContent>
      </Dialog>
    </>
  );
};

export default AssistantSelector;