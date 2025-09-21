#!/usr/bin/env python3
"""
Comprehensive test script to validate the entire parsing and session flow
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_parsing_endpoint():
    """Test the debug parsing endpoint"""
    print("\n🔍 Testing Parsing Endpoint")
    print("=" * 40)
    
    test_messages = [
        "I wanted to travel to wayanad with 5 other of my friends on 2nd october to 5th october",
        "Budget is 5000 per person",
        "I love trekking and photography"
    ]
    
    for message in test_messages:
        print(f"\nTesting: '{message}'")
        try:
            response = requests.post(f"{BASE_URL}/api/chat/debug/parse", 
                                   json={"message": message})
            if response.status_code == 200:
                result = response.json()
                fields = result["parsing_result"]["fields"]
                print("✅ Parsed successfully:")
                for key, value in fields.items():
                    if value is not None and value != [] and value != '':
                        print(f"  {key}: {value}")
            else:
                print(f"❌ Failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error: {e}")

def test_full_conversation():
    """Test a complete conversation flow"""
    print("\n💬 Testing Full Conversation Flow")
    print("=" * 40)
    
    # Start a new chat session
    print("\n1. Starting chat session...")
    response = requests.post(f"{BASE_URL}/api/chat/start")
    if response.status_code != 200:
        print(f"❌ Failed to start chat: {response.status_code}")
        return
    
    session_data = response.json()
    session_id = session_data["session_id"]
    print(f"✅ Session created: {session_id}")
    
    # Test the comprehensive message
    print("\n2. Sending comprehensive message...")
    message = "I wanted to travel to wayanad with 5 other of my friends on 2nd october to 5th october. Budget is 6000 per person. I love trekking and photography."
    
    response = requests.post(f"{BASE_URL}/api/chat/message", 
                           json={"session_id": session_id, "message": message})
    
    if response.status_code != 200:
        print(f"❌ Failed to send message: {response.status_code}")
        return
    
    chat_response = response.json()
    print(f"📝 Response: {chat_response['message']}")
    print(f"🔄 Status: {chat_response['status']}")
    
    # Check session status
    print("\n3. Checking session status...")
    response = requests.get(f"{BASE_URL}/api/chat/session/{session_id}/status")
    if response.status_code == 200:
        status = response.json()
        print("📊 Session Status:")
        print(f"  Collected Fields: {status['collected_fields']}")
        print(f"  Missing Fields: {status['missing_fields']}")
        print(f"  Ready for Planning: {status['ready_for_planning']}")
        
        # If still missing fields, send another message
        if status['missing_fields']:
            print(f"\n4. Still missing: {status['missing_fields']}")
            if 'budget_per_person' in status['missing_fields']:
                print("Sending budget message...")
                budget_response = requests.post(f"{BASE_URL}/api/chat/message", 
                                             json={"session_id": session_id, "message": "My budget is 6000 per person"})
                if budget_response.status_code == 200:
                    budget_data = budget_response.json()
                    print(f"📝 Budget Response: {budget_data['message']}")
    
    return session_id

def check_backend_logs():
    """Check if backend is running"""
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Backend is running")
            return True
        else:
            print(f"❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        return False

def main():
    print("🚀 Travel AI - Full Flow Test")
    print("=" * 50)
    
    # Check if backend is running
    if not check_backend_logs():
        print("\n💡 Make sure the backend server is running:")
        print("   cd backend && python -m app.main")
        return
    
    # Test parsing
    test_parsing_endpoint()
    
    # Test full conversation
    test_full_conversation()
    
    print("\n🎯 Test Summary:")
    print("1. Check the backend logs for detailed parsing information")
    print("2. Verify that extracted fields match expected values:")
    print("   - destination: 'Wayanad'")
    print("   - start_date: '2025-10-02'") 
    print("   - end_date: '2025-10-05'")
    print("   - pax_total: 6 (user + 5 friends)")
    print("   - budget_per_person: 6000")
    print("3. System should not ask repetitive questions")

if __name__ == "__main__":
    main()
