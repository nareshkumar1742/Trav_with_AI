import React, { useState, useEffect } from 'react';
import { 
  RefreshCw, 
  CheckCircle, 
  AlertCircle, 
  FileText, 
  Database,
  Users,
  Settings
} from 'lucide-react';

const AdminPanel = ({ onStatusUpdate, systemStatus }) => {
  const [loading, setLoading] = useState(false);
  const [reports, setReports] = useState({});
  const [recentSessions, setRecentSessions] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    if (systemStatus?.csv_data_loaded) {
      loadReports();
      loadRecentSessions();
    }
  }, [systemStatus]);


  const reloadData = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/admin/reload-data', {
        method: 'POST',
      });

      if (response.ok) {
        alert('Data reloaded successfully!');
        onStatusUpdate && onStatusUpdate();
      } else {
        throw new Error('Failed to reload data');
      }
    } catch (error) {
      console.error('Error reloading data:', error);
      alert(`Error: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const loadReports = async () => {
    try {
      const [ingestResponse, schemaResponse] = await Promise.all([
        fetch('/api/admin/reports/ingest'),
        fetch('/api/admin/reports/schema')
      ]);

      const reports = {};
      if (ingestResponse.ok) {
        reports.ingest = await ingestResponse.json();
      }
      if (schemaResponse.ok) {
        reports.schema = await schemaResponse.json();
      }

      setReports(reports);
    } catch (error) {
      console.error('Error loading reports:', error);
    }
  };

  const loadRecentSessions = async () => {
    try {
      const response = await fetch('/api/admin/sessions/recent');
      if (response.ok) {
        const data = await response.json();
        setRecentSessions(data.sessions || []);
      }
    } catch (error) {
      console.error('Error loading recent sessions:', error);
    }
  };

  const cleanupSessions = async () => {
    if (!window.confirm('Are you sure you want to cleanup old sessions?')) {
      return;
    }

    try {
      const response = await fetch('/api/admin/cleanup-sessions', {
        method: 'POST',
      });

      if (response.ok) {
        const result = await response.json();
        alert(result.message);
        loadRecentSessions();
      } else {
        throw new Error('Failed to cleanup sessions');
      }
    } catch (error) {
      console.error('Error cleaning up sessions:', error);
      alert(`Error: ${error.message}`);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'ready': return 'text-green-600 bg-green-100';
      case 'data_loaded_no_categories': return 'text-yellow-600 bg-yellow-100';
      default: return 'text-red-600 bg-red-100';
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">Admin Panel</h1>
        
        {/* System Status */}
        {systemStatus && (
          <div className="flex items-center space-x-4 mb-6">
            <div className={`px-3 py-2 rounded-full text-sm font-medium ${getStatusColor(systemStatus.system_status)}`}>
              <div className="flex items-center">
                {systemStatus.system_status === 'ready' ? (
                  <CheckCircle size={16} className="mr-2" />
                ) : (
                  <AlertCircle size={16} className="mr-2" />
                )}
                System Status: {systemStatus.system_status.replace('_', ' ').toUpperCase()}
              </div>
            </div>
            <div className="text-sm text-gray-600">
              Data Loaded: {systemStatus.csv_data_loaded ? 'Yes' : 'No'}
            </div>
            <div className="text-sm text-gray-600">
              Recent Sessions: {systemStatus.recent_sessions}
            </div>
          </div>
        )}

        {/* Tab Navigation */}
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            {['overview', 'data', 'reports', 'sessions'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`py-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab
                    ? 'border-indigo-500 text-indigo-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <Database className="h-8 w-8 text-indigo-600" />
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-500">Data Status</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {systemStatus?.csv_data_loaded ? 'Loaded' : 'Not Loaded'}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <Users className="h-8 w-8 text-green-600" />
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-500">Recent Sessions</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {systemStatus?.recent_sessions || 0}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <FileText className="h-8 w-8 text-blue-600" />
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-500">Categories</p>
                <p className="text-2xl font-semibold text-gray-900">
                  {Object.keys(systemStatus?.data_summary?.categories || {}).length}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <Settings className="h-8 w-8 text-purple-600" />
              <div className="ml-3">
                <p className="text-sm font-medium text-gray-500">Last Load</p>
                <p className="text-sm font-semibold text-gray-900">
                  {systemStatus?.last_csv_load ? new Date(systemStatus.last_csv_load).toLocaleString() : 'Never'}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Data Management Tab */}
      {activeTab === 'data' && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h2 className="text-xl font-semibold mb-6">Data Management</h2>
          
          {/* CSV Auto-Loading Status */}
          <div className="mb-8">
            <h3 className="text-lg font-medium mb-4">CSV Data Status</h3>
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-center mb-2">
                <Database className="h-5 w-5 text-blue-600 mr-2" />
                <h4 className="font-medium text-blue-900">Auto-Loading Configuration</h4>
              </div>
              <p className="text-sm text-blue-800 mb-3">
                The system automatically loads CSV files from the <code className="bg-blue-100 px-1 rounded">data/user_csvs/</code> directory on startup.
                Simply place your CSV files in that directory and restart the backend server.
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                <div>
                  <strong>Expected CSV Files:</strong>
                  <ul className="list-disc list-inside mt-1 text-blue-700">
                    <li>vehicles_details.csv (or similar with 'vehicle')</li>
                    <li>hotels_booking.csv (or similar with 'hotel')</li>
                    <li>hotels_availability.csv (with 'availability')</li>
                    <li>tourism_spot.csv (with 'tourism' or 'spot')</li>
                  </ul>
                </div>
                <div>
                  <strong>Current Status:</strong>
                  <div className={`mt-1 px-2 py-1 rounded text-xs font-medium ${getStatusColor(systemStatus?.system_status)}`}>
                    {systemStatus?.system_status === 'ready' ? 'Data Loaded & Ready' : 
                     systemStatus?.csv_data_loaded ? 'Data Loaded (Processing)' : 'No Data Loaded'}
                  </div>
                  {systemStatus?.last_csv_load && (
                    <p className="text-xs text-gray-600 mt-1">
                      Last loaded: {new Date(systemStatus.last_csv_load).toLocaleString()}
                    </p>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Data Actions */}
          <div className="flex space-x-4">
            <button
              onClick={reloadData}
              disabled={loading}
              className="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors flex items-center"
            >
              <RefreshCw size={16} className="mr-2" />
              Reload Existing Data
            </button>
            <button
              onClick={() => onStatusUpdate && onStatusUpdate()}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors flex items-center"
            >
              <RefreshCw size={16} className="mr-2" />
              Refresh Status
            </button>
          </div>

          {/* Data Summary */}
          {systemStatus?.data_summary?.categories && (
            <div className="mt-8">
              <h3 className="text-lg font-medium mb-4">Data Summary</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {Object.entries(systemStatus.data_summary.categories).map(([category, data]) => (
                  <div key={category} className="border rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 capitalize">{category}</h4>
                    <p className="text-2xl font-bold text-indigo-600">{data.rows}</p>
                    <p className="text-sm text-gray-600">{data.columns.length} columns</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Reports Tab */}
      {activeTab === 'reports' && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h2 className="text-xl font-semibold mb-6">Data Processing Reports</h2>
          
          {/* Ingestion Report */}
          {reports.ingest && (
            <div className="mb-8">
              <h3 className="text-lg font-medium mb-4">CSV Ingestion Report</h3>
              <div className="bg-gray-50 rounded-lg p-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                  <div>
                    <span className="text-sm text-gray-600">Timestamp:</span>
                    <p className="font-medium">{new Date(reports.ingest.timestamp).toLocaleString()}</p>
                  </div>
                  <div>
                    <span className="text-sm text-gray-600">Files Processed:</span>
                    <p className="font-medium">{Object.keys(reports.ingest.processed_files || {}).length}</p>
                  </div>
                  <div>
                    <span className="text-sm text-gray-600">Errors:</span>
                    <p className="font-medium text-red-600">{reports.ingest.errors?.length || 0}</p>
                  </div>
                </div>
                
                {reports.ingest.processed_files && (
                  <div>
                    <h4 className="font-medium mb-2">Processed Files:</h4>
                    <div className="space-y-2">
                      {Object.entries(reports.ingest.processed_files).map(([category, info]) => (
                        <div key={category} className="flex justify-between items-center p-2 bg-white rounded border">
                          <div>
                            <span className="font-medium capitalize">{category}</span>
                            <span className="text-sm text-gray-600 ml-2">({info.rows} rows)</span>
                          </div>
                          <span className="text-sm text-green-600">{info.status}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Schema Report */}
          {reports.schema && (
            <div>
              <h3 className="text-lg font-medium mb-4">Schema Analysis Report</h3>
              <div className="space-y-4">
                {reports.schema.map((schemaInfo, index) => (
                  <div key={index} className="bg-gray-50 rounded-lg p-4">
                    <h4 className="font-medium mb-2 capitalize">{schemaInfo.category}</h4>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <span className="text-sm text-gray-600">Original Columns:</span>
                        <p className="text-sm">{schemaInfo.original_columns?.join(', ')}</p>
                      </div>
                      <div>
                        <span className="text-sm text-gray-600">Final Columns:</span>
                        <p className="text-sm">{schemaInfo.final_columns?.join(', ')}</p>
                      </div>
                    </div>
                    {schemaInfo.validation?.warnings?.length > 0 && (
                      <div className="mt-2">
                        <span className="text-sm text-yellow-600">Warnings:</span>
                        <ul className="text-sm text-yellow-600 ml-4">
                          {schemaInfo.validation.warnings.map((warning, wIndex) => (
                            <li key={wIndex}>• {warning}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sessions Tab */}
      {activeTab === 'sessions' && (
        <div className="bg-white rounded-lg shadow-lg p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-semibold">Session Management</h2>
            <div className="space-x-2">
              <button
                onClick={loadRecentSessions}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Refresh
              </button>
              <button
                onClick={cleanupSessions}
                className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
              >
                Cleanup Old Sessions
              </button>
            </div>
          </div>

          {/* Recent Sessions */}
          <div>
            <h3 className="text-lg font-medium mb-4">Recent Sessions</h3>
            {recentSessions.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Session ID
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Destination
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Created
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Updated
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {recentSessions.map((session, index) => (
                      <tr key={index}>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                          {session.session_id}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                          {session.destination || '-'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                            session.status === 'itinerary_ready' 
                              ? 'bg-green-100 text-green-800'
                              : session.status === 'awaiting_clarification'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-gray-100 text-gray-800'
                          }`}>
                            {session.status?.replace('_', ' ')}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {session.created_at ? new Date(session.created_at).toLocaleString() : '-'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {session.updated_at ? new Date(session.updated_at).toLocaleString() : '-'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-gray-600">No recent sessions found.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminPanel;
