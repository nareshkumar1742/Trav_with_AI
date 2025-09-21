import React, { useState, useEffect } from 'react';
import ChatDrawer from './components/ChatDrawer';
import ItineraryViewer from './components/ItineraryViewer';
import AdminPanel from './components/AdminPanel';
import './App.css';

function App() {
  const [currentView, setCurrentView] = useState('landing');
  const [sessionId, setSessionId] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);

  useEffect(() => {
    // Check system status on load
    checkSystemStatus();
  }, []);

  const checkSystemStatus = async () => {
    try {
      const response = await fetch('/api/admin/status');
      const status = await response.json();
      setSystemStatus(status);
    } catch (error) {
      console.error('Failed to check system status:', error);
    }
  };

  const startChat = async () => {
    if (!systemStatus?.csv_data_loaded) {
      alert('System not ready. CSV data is still loading or not available. Please check the Admin panel for status.');
      setCurrentView('admin');
      return;
    }

    try {
      const response = await fetch('/api/chat/start', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (response.ok) {
        const data = await response.json();
        setSessionId(data.session_id);
        setCurrentView('chat');
      } else {
        throw new Error('Failed to start chat');
      }
    } catch (error) {
      console.error('Error starting chat:', error);
      alert('Failed to start chat. Please try again.');
    }
  };

  const viewItinerary = () => {
    if (sessionId) {
      setCurrentView('itinerary');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center">
              <h1 className="text-2xl font-bold text-indigo-600">RoamAI</h1>
              <span className="ml-2 text-sm text-gray-500">Travel Planning Assistant</span>
            </div>
            <nav className="flex space-x-4">
              <button
                onClick={() => setCurrentView('landing')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  currentView === 'landing' 
                    ? 'bg-indigo-100 text-indigo-700' 
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                Home
              </button>
              {sessionId && (
                <>
                  <button
                    onClick={() => setCurrentView('chat')}
                    className={`px-3 py-2 rounded-md text-sm font-medium ${
                      currentView === 'chat' 
                        ? 'bg-indigo-100 text-indigo-700' 
                        : 'text-gray-500 hover:text-gray-700'
                    }`}
                  >
                    Chat
                  </button>
                  <button
                    onClick={viewItinerary}
                    className={`px-3 py-2 rounded-md text-sm font-medium ${
                      currentView === 'itinerary' 
                        ? 'bg-indigo-100 text-indigo-700' 
                        : 'text-gray-500 hover:text-gray-700'
                    }`}
                  >
                    Itinerary
                  </button>
                </>
              )}
              <button
                onClick={() => setCurrentView('admin')}
                className={`px-3 py-2 rounded-md text-sm font-medium ${
                  currentView === 'admin' 
                    ? 'bg-indigo-100 text-indigo-700' 
                    : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                Admin
              </button>
            </nav>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
        {currentView === 'landing' && (
          <LandingPage 
            onStartChat={startChat} 
            systemStatus={systemStatus}
            onRefreshStatus={checkSystemStatus}
          />
        )}
        
        {currentView === 'chat' && sessionId && (
          <ChatDrawer 
            sessionId={sessionId} 
            onItineraryReady={viewItinerary}
          />
        )}
        
        {currentView === 'itinerary' && sessionId && (
          <ItineraryViewer 
            sessionId={sessionId}
            onBackToChat={() => setCurrentView('chat')}
          />
        )}
        
        {currentView === 'admin' && (
          <AdminPanel 
            onStatusUpdate={checkSystemStatus}
            systemStatus={systemStatus}
          />
        )}
      </main>
    </div>
  );
}

// Landing Page Component
function LandingPage({ onStartChat, systemStatus, onRefreshStatus }) {
  return (
    <div className="text-center">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-4xl font-bold text-gray-900 sm:text-5xl md:text-6xl">
          Plan Your Perfect Trip with
          <span className="text-indigo-600"> RoamAI</span>
        </h1>
        <p className="mt-3 max-w-md mx-auto text-base text-gray-500 sm:text-lg md:mt-5 md:text-xl md:max-w-3xl">
          AI-powered travel planning using your own data. Get personalized itineraries for 
          vehicles, hotels, and attractions based on your preferences and budget.
        </p>
        
        <div className="mt-8">
          {systemStatus && (
            <div className={`inline-flex items-center px-4 py-2 rounded-full text-sm font-medium mb-6 ${
              systemStatus.system_status === 'ready' 
                ? 'bg-green-100 text-green-800' 
                : 'bg-yellow-100 text-yellow-800'
            }`}>
              <div className={`w-2 h-2 rounded-full mr-2 ${
                systemStatus.system_status === 'ready' ? 'bg-green-400' : 'bg-yellow-400'
              }`}></div>
              System Status: {systemStatus.system_status === 'ready' ? 'Ready' : 'Data Loading Required'}
            </div>
          )}
          
          <div className="mt-5 max-w-lg mx-auto sm:flex sm:justify-center">
            <div className="rounded-md shadow">
              <button
                onClick={onStartChat}
                className="w-full flex items-center justify-center px-8 py-3 border border-transparent text-base font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 md:py-4 md:text-lg md:px-10 transition-colors"
              >
                Try RoamAI
              </button>
            </div>
            <div className="mt-3 rounded-md shadow sm:mt-0 sm:ml-3">
              <button
                onClick={onRefreshStatus}
                className="w-full flex items-center justify-center px-8 py-3 border border-transparent text-base font-medium rounded-md text-indigo-600 bg-white hover:bg-gray-50 md:py-4 md:text-lg md:px-10 transition-colors"
              >
                Refresh Status
              </button>
            </div>
          </div>
        </div>

        {/* Features */}
        <div className="mt-20">
          <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-3">
            <div className="pt-6">
              <div className="flow-root bg-white rounded-lg px-6 pb-8">
                <div className="-mt-6">
                  <div className="inline-flex items-center justify-center p-3 bg-indigo-500 rounded-md shadow-lg">
                    <svg className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 13l-6-3" />
                    </svg>
                  </div>
                  <h3 className="mt-8 text-lg font-medium text-gray-900 tracking-tight">Smart Planning</h3>
                  <p className="mt-5 text-base text-gray-500">
                    AI-powered algorithms match your preferences with available vehicles, hotels, and attractions.
                  </p>
                </div>
              </div>
            </div>

            <div className="pt-6">
              <div className="flow-root bg-white rounded-lg px-6 pb-8">
                <div className="-mt-6">
                  <div className="inline-flex items-center justify-center p-3 bg-indigo-500 rounded-md shadow-lg">
                    <svg className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1" />
                    </svg>
                  </div>
                  <h3 className="mt-8 text-lg font-medium text-gray-900 tracking-tight">Budget Optimization</h3>
                  <p className="mt-5 text-base text-gray-500">
                    Get the best value for your budget with intelligent cost optimization and transparent pricing.
                  </p>
                </div>
              </div>
            </div>

            <div className="pt-6">
              <div className="flow-root bg-white rounded-lg px-6 pb-8">
                <div className="-mt-6">
                  <div className="inline-flex items-center justify-center p-3 bg-indigo-500 rounded-md shadow-lg">
                    <svg className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3a4 4 0 118 0v4m-4 8l-6-6m0 6l6-6" />
                    </svg>
                  </div>
                  <h3 className="mt-8 text-lg font-medium text-gray-900 tracking-tight">Your Data</h3>
                  <p className="mt-5 text-base text-gray-500">
                    Use your own CSV data for vehicles, hotels, and attractions for completely personalized results.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
