#!/usr/bin/env python3
"""
End-to-end workflow test for Travel AI application.
This script tests the complete flow from CSV ingestion to itinerary generation.
"""

import requests
import json
import time
import os
from pathlib import Path


class TravelAITester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.session_id = None
        
    def test_health_check(self):
        """Test if the backend server is running."""
        print("🔍 Testing health check...")
        try:
            response = requests.get(f"{self.base_url}/health")
            if response.status_code == 200:
                print("✅ Backend server is running")
                return True
            else:
                print(f"❌ Backend server returned status {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            print(f"❌ Cannot connect to backend server: {e}")
            return False
    
    def test_csv_loading(self):
        """Test CSV data loading."""
        print("\n📊 Testing CSV data loading...")
        
        # First check if CSV files exist
        csv_files = list(Path(".").glob("*.csv"))
        if not csv_files:
            print("❌ No CSV files found in current directory")
            return False
        
        print(f"Found {len(csv_files)} CSV files: {[f.name for f in csv_files]}")
        
        # Test loading CSV data
        try:
            payload = {
                "folder_path": str(Path(".").absolute()),
                "force_reload": True
            }
            
            response = requests.post(f"{self.base_url}/api/admin/load-csv", json=payload)
            
            if response.status_code == 200:
                result = response.json()
                print("✅ CSV data loaded successfully")
                print(f"   Processed files: {list(result['data']['processed_files'].keys())}")
                return True
            else:
                error = response.json()
                print(f"❌ Failed to load CSV data: {error.get('detail', 'Unknown error')}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Error loading CSV data: {e}")
            return False
    
    def test_system_status(self):
        """Test system status check."""
        print("\n📋 Testing system status...")
        try:
            response = requests.get(f"{self.base_url}/api/admin/status")
            if response.status_code == 200:
                status = response.json()
                print("✅ System status retrieved")
                print(f"   CSV data loaded: {status['csv_data_loaded']}")
                print(f"   System status: {status['system_status']}")
                print(f"   Recent sessions: {status['recent_sessions']}")
                return status['csv_data_loaded']
            else:
                print(f"❌ Failed to get system status: {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            print(f"❌ Error getting system status: {e}")
            return False
    
    def test_chat_start(self):
        """Test starting a chat session."""
        print("\n💬 Testing chat session start...")
        try:
            response = requests.post(f"{self.base_url}/api/chat/start")
            if response.status_code == 200:
                result = response.json()
                self.session_id = result['session_id']
                print(f"✅ Chat session started: {self.session_id}")
                print(f"   Welcome message: {result['message'][:50]}...")
                return True
            else:
                error = response.json()
                print(f"❌ Failed to start chat: {error.get('detail', 'Unknown error')}")
                return False
        except requests.exceptions.RequestException as e:
            print(f"❌ Error starting chat: {e}")
            return False
    
    def test_chat_message(self, message):
        """Test sending a chat message."""
        print(f"\n💭 Testing chat message: '{message[:30]}...'")
        if not self.session_id:
            print("❌ No active session")
            return False
        
        try:
            payload = {
                "session_id": self.session_id,
                "message": message
            }
            
            response = requests.post(f"{self.base_url}/api/chat/message", json=payload)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Message sent successfully")
                print(f"   Status: {result['status']}")
                print(f"   Response: {result['message'][:100]}...")
                
                if result.get('structured_fields'):
                    print(f"   Extracted fields: {list(result['structured_fields'].keys())}")
                
                if result.get('quick_replies'):
                    print(f"   Quick replies: {result['quick_replies']}")
                
                return result['status']
            else:
                error = response.json()
                print(f"❌ Failed to send message: {error.get('detail', 'Unknown error')}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Error sending message: {e}")
            return False
    
    def test_itinerary_generation(self):
        """Test itinerary retrieval."""
        print("\n🗺️ Testing itinerary generation...")
        if not self.session_id:
            print("❌ No active session")
            return False
        
        try:
            response = requests.get(f"{self.base_url}/api/chat/itinerary/{self.session_id}")
            
            if response.status_code == 200:
                itinerary = response.json()
                print("✅ Itinerary generated successfully")
                
                # Check itinerary structure
                if 'chosen' in itinerary:
                    chosen = itinerary['chosen']
                    if chosen.get('vehicle'):
                        print(f"   Vehicle: {chosen['vehicle'].get('vehicle_type')} - ₹{chosen['vehicle'].get('total_cost')}")
                    if chosen.get('hotel'):
                        print(f"   Hotel: {chosen['hotel'].get('hotel_name')} - ₹{chosen['hotel'].get('total_cost')}")
                
                if 'estimated_total_cost' in itinerary:
                    print(f"   Total cost: ₹{itinerary['estimated_total_cost']}")
                
                if 'day_plan' in itinerary:
                    print(f"   Days planned: {len(itinerary['day_plan'])}")
                
                return True
            else:
                error = response.json()
                print(f"❌ Failed to get itinerary: {error.get('detail', 'Unknown error')}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Error getting itinerary: {e}")
            return False
    
    def test_full_workflow(self):
        """Test the complete workflow."""
        print("🚀 Starting Travel AI End-to-End Test")
        print("=" * 50)
        
        # Test sequence
        tests = [
            ("Health Check", self.test_health_check),
            ("CSV Loading", self.test_csv_loading),
            ("System Status", self.test_system_status),
            ("Chat Start", self.test_chat_start),
        ]
        
        # Run basic tests
        for test_name, test_func in tests:
            result = test_func()
            if not result:
                print(f"\n❌ Test failed at: {test_name}")
                return False
            time.sleep(1)  # Brief pause between tests
        
        # Test conversation flow
        conversation_tests = [
            "I want to visit Wayanad for 3 days with 4 people. My budget is 5000 per person.",
            "I love trekking and photography.",
            "Start date is 2025-10-15 and end date is 2025-10-17."
        ]
        
        final_status = None
        for message in conversation_tests:
            status = self.test_chat_message(message)
            if status:
                final_status = status
                time.sleep(2)  # Allow processing time
            else:
                print(f"\n❌ Conversation test failed")
                return False
        
        # If itinerary is ready, test retrieval
        if final_status == "itinerary_ready":
            if not self.test_itinerary_generation():
                return False
        
        print("\n" + "=" * 50)
        print("🎉 All tests passed successfully!")
        print("✅ Travel AI application is working correctly")
        
        return True


def main():
    """Main test execution."""
    print("Travel AI - End-to-End Workflow Test")
    print("====================================")
    
    # Check if we're in the right directory
    if not Path("backend").exists() or not Path("frontend").exists():
        print("❌ Please run this script from the Travel_AI root directory")
        return False
    
    # Create tester instance
    tester = TravelAITester()
    
    # Run the full workflow test
    success = tester.test_full_workflow()
    
    if success:
        print("\n🎯 Recommendations:")
        print("1. Your Travel AI application is ready to use!")
        print("2. Start the frontend with 'start_frontend.bat'")
        print("3. Access the application at http://localhost:3000")
        print("4. Try the chat interface with your own travel plans")
    else:
        print("\n🔧 Troubleshooting:")
        print("1. Ensure the backend server is running (start_backend.bat)")
        print("2. Check that your CSV files are in the correct format")
        print("3. Verify your OpenAI API key is set in backend/.env")
        print("4. Check the console logs for detailed error messages")
    
    return success


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
