'use client';

import { useState, useRef, useEffect } from 'react';
import { chatApi, ChatMessage } from '../lib/api';

interface ChatBoxProps {
  userSubjectId: string;
  user_email: string;
}

export default function ChatBox({ userSubjectId, user_email }: ChatBoxProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string>('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    loadOrCreateConversation();
  }, []); 

  useEffect(() => {
    scrollToBottom();
  }, [messages]); 
  
  const loadOrCreateConversation = async () => {
    let convId = localStorage.getItem('currentConversationId');
    
    if (!convId) {
      convId = crypto.randomUUID();
      localStorage.setItem('currentConversationId', convId);
    }
    
    setConversationId(convId);
    
    try {
      const history = await chatApi.getHistory(user_email, convId);
      setMessages(history);
    } catch (error) {
      console.error('Error loading chat history:', error);
    }
  };

  const handleSend = async () => {
    if (!input.trim() || loading || !conversationId) return;

    const currentInput = input;
    
    // Optimistic UI update
    const userMessage: ChatMessage = {
      conversation_id: conversationId,
      user_email: user_email,
      message_type: 'user',
      question: currentInput,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      // Save user message to database
      await chatApi.saveMessage({
        conversation_id: conversationId,
        user_email: user_email,
        message_type: 'user',
        question: currentInput,
      });

      // Get AI response
      const response = await chatApi.ask(user_email, currentInput, userSubjectId);  // ✅ Pass userSubjectId
      
      const assistantMessage: ChatMessage = {
        conversation_id: conversationId,
        user_email: user_email,
        message_type: 'assistant',
        response: response.answer,
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);

      // Save assistant message to database
      await chatApi.saveMessage({
        conversation_id: conversationId,
        user_email: user_email,
        message_type: 'assistant',
        response: response.answer,
      });
    } catch (error) {
      const errorMessage: ChatMessage = {
        conversation_id: conversationId,
        user_email: user_email,
        message_type: 'assistant',
        response: 'Sorry, I encountered an error. Please try again.',
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMessage]);
      console.error('Chat error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-50">
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center text-gray-500 mt-20">
            <p className="text-lg font-medium">Ask me anything about your materials</p>
            <p className="text-sm mt-2">Upload some documents to get started!</p>
          </div>
        ) : (
          messages.map((message, index) => (
            <div
              key={message.id || index}
              className={`flex ${
                message.message_type === 'user' ? 'justify-end' : 'justify-start'
              }`}
            >
              <div
                className={`max-w-[70%] rounded-lg px-4 py-3 ${
                  message.message_type === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-white text-gray-900 border border-gray-200 shadow-sm'
                }`}
              >
                <p className="text-sm whitespace-pre-wrap">
                  {message.message_type === 'user' ? message.question : message.response}
                </p>
                {message.created_at && (
                  <p
                    className={`text-xs mt-1 ${
                      message.message_type === 'user' ? 'text-blue-100' : 'text-gray-400'
                    }`}
                  >
                    {new Date(message.created_at).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </p>
                )}
              </div>
            </div>
          ))
        )}
        
        {loading && (
          <div className="flex justify-start">
            <div className="bg-white border border-gray-200 rounded-lg px-4 py-3 shadow-sm">
              <div className="flex space-x-2">
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0.2s]" />
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:0.4s]" />
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      <div className="border-t border-gray-200 bg-white p-4">
        <div className="flex gap-3">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask a question about your study materials..."
            rows={1}
            disabled={loading}
            className="flex-1 resize-none border border-gray-300 rounded-lg px-4 py-3 text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || loading}
            className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium transition-colors"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}