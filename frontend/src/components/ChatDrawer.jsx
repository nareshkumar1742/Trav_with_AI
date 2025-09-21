import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { Send, User, Bot, Loader } from 'lucide-react';

const ChatDrawer = ({ sessionId, onItineraryReady }) => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionStatus, setSessionStatus] = useState('awaiting_clarification');
  const [quickReplies, setQuickReplies] = useState([]);
  const [collectedFields, setCollectedFields] = useState({});
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (sessionId) {
      loadChatHistory();
    }
  }, [sessionId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadChatHistory = async () => {
    try {
      const response = await fetch(`/api/chat/history/${sessionId}`);
      if (response.ok) {
        const data = await response.json();
        setMessages(data.history || []);
        setSessionStatus(data.status);
        setCollectedFields(data.collected_fields || {});
      }
    } catch (error) {
      console.error('Error loading chat history:', error);
    }
  };

  const sendMessage = async (message = inputMessage) => {
    if (!message.trim() || isLoading) return;

    const userMessage = {
      role: 'user',
      message: message,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);
    setQuickReplies([]);

    try {
      const response = await fetch('/api/chat/message', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: sessionId,
          message: message
        }),
      });

      if (response.ok) {
        const data = await response.json();
        
        const assistantMessage = {
          role: 'assistant',
          message: data.message,
          timestamp: data.timestamp
        };

        setMessages(prev => [...prev, assistantMessage]);
        setSessionStatus(data.status);
        setQuickReplies(data.quick_replies || []);
        
        if (data.structured_fields) {
          setCollectedFields(prev => ({ ...prev, ...data.structured_fields }));
        }
        
        // Force refresh the session status after every message
        setTimeout(() => {
          loadChatHistory();
        }, 500);

        if (data.status === 'itinerary_ready') {
          setTimeout(() => {
            onItineraryReady && onItineraryReady();
          }, 2000);
        }
      } else {
        throw new Error('Failed to send message');
      }
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        role: 'assistant',
        message: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickReply = (reply) => {
    sendMessage(reply);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="max-w-4xl mx-auto bg-white rounded-lg shadow-lg overflow-hidden">
      {/* Header */}
      <div className="bg-indigo-600 text-white p-4">
        <h2 className="text-xl font-semibold">Chat with RoamAI</h2>
        <p className="text-indigo-200 text-sm">
          Status: {sessionStatus.replace('_', ' ').toUpperCase()}
        </p>
      </div>

      {/* Collected Information Panel */}
      {Object.keys(collectedFields).length > 0 && (
        <div className="bg-gray-50 p-4 border-b">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">Trip Information</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            {collectedFields.destination && (
              <div>
                <span className="text-gray-500">Destination:</span>
                <span className="ml-1 font-medium">{collectedFields.destination}</span>
              </div>
            )}
            {collectedFields.start_date && (
              <div>
                <span className="text-gray-500">Start:</span>
                <span className="ml-1 font-medium">{collectedFields.start_date}</span>
              </div>
            )}
            {collectedFields.end_date && (
              <div>
                <span className="text-gray-500">End:</span>
                <span className="ml-1 font-medium">{collectedFields.end_date}</span>
              </div>
            )}
            {collectedFields.pax_total && collectedFields.pax_total > 0 && (
              <div>
                <span className="text-gray-500">People:</span>
                <span className="ml-1 font-medium">{collectedFields.pax_total}</span>
              </div>
            )}
            {collectedFields.budget_per_person && (
              <div>
                <span className="text-gray-500">Budget/Person:</span>
                <span className="ml-1 font-medium">₹{collectedFields.budget_per_person}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="h-96 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, index) => (
          <div key={index} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
              msg.role === 'user' 
                ? 'bg-indigo-600 text-white' 
                : 'bg-gray-100 text-gray-800'
            }`}>
              <div className="flex items-center mb-1">
                {msg.role === 'user' ? (
                  <User size={16} className="mr-2" />
                ) : (
                  <Bot size={16} className="mr-2" />
                )}
                <span className="text-xs opacity-75">
                  {formatTimestamp(msg.timestamp)}
                </span>
              </div>
              <div className="text-sm">
                {msg.role === 'assistant' ? (
                  <ReactMarkdown>{msg.message}</ReactMarkdown>
                ) : (
                  msg.message
                )}
              </div>
            </div>
          </div>
        ))}
        
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 text-gray-800 px-4 py-2 rounded-lg max-w-xs">
              <div className="flex items-center">
                <Loader size={16} className="mr-2 animate-spin" />
                <span className="text-sm">RoamAI is thinking...</span>
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Quick Replies */}
      {quickReplies.length > 0 && (
        <div className="px-4 py-2 bg-gray-50 border-t">
          <div className="flex flex-wrap gap-2">
            {quickReplies.map((reply, index) => (
              <button
                key={index}
                onClick={() => handleQuickReply(reply)}
                className="px-3 py-1 text-sm bg-indigo-100 text-indigo-700 rounded-full hover:bg-indigo-200 transition-colors"
                disabled={isLoading}
              >
                {reply}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="p-4 border-t">
        <div className="flex space-x-2">
          <textarea
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your message here... (Press Enter to send)"
            className="flex-1 p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent resize-none"
            rows="2"
            disabled={isLoading}
          />
          <button
            onClick={() => sendMessage()}
            disabled={isLoading || !inputMessage.trim()}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <Send size={20} />
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatDrawer;
