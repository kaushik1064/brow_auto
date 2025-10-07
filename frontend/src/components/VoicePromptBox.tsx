'use client';

import { useState, useRef } from 'react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Mic, Send, Paperclip, MicOff } from 'lucide-react';
import { motion } from 'framer-motion';

interface VoicePromptBoxProps {
  onSend?: (message: string, files?: File[]) => void;
  isLoading?: boolean;
  placeholder?: string;
}

export const VoicePromptBox: React.FC<VoicePromptBoxProps> = ({
  onSend = () => {},
  isLoading = false,
  placeholder = "Type your message here..."
}) => {
  const [input, setInput] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  
  const handleSubmit = () => {
    if (input.trim()) {
      onSend(input);
      setInput("");
    }
  };

  const toggleRecording = () => {
    setIsRecording(!isRecording);
    // Add your voice recording logic here
  };

  return (
    <div className="flex items-center gap-2 p-3 border rounded-lg bg-background">
      <Button
        variant="ghost"
        size="icon"
        onClick={toggleRecording}
        className={isRecording ? "text-red-500" : ""}
      >
        {isRecording ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
      </Button>
      
      <Textarea
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder={placeholder}
        className="flex-1 min-h-[40px] max-h-[120px] resize-none"
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit();
          }
        }}
      />
      
      <Button
        onClick={handleSubmit}
        disabled={!input.trim() || isLoading}
        size="icon"
      >
        <Send className="h-4 w-4" />
      </Button>
    </div>
  );
};
