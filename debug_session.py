#!/usr/bin/env python3
"""
Debug and fix session issue directly
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def start_new_session():
    """Start a fresh session and test the complete flow"""
    print("🚀 Starting new session and testing complete flow...")
    
    # Step 1: Start session
    response = requests.post(f"{BASE_URL}/api/chat/start")
    if response.status_code != 200:
        print(f"❌ Failed to start session: {response.status_code}")
        return None
    
    session_data = response.json()
    session_id = session_data["session_id"]
    print(f"✅ Session started: {session_id}")
    
    # Step 2: Send the problematic message
    message = "I wanted to travel to wayanad with three other of my friends on 2nd october to 5th october"
    print(f"\n📝 Sending message: '{message}'")
    
    response = requests.post(f"{BASE_URL}/api/chat/message", 
                           json={"session_id": session_id, "message": message})
    
    if response.status_code != 200:
        print(f"❌ Failed to send message: {response.status_code}")
        return session_id
    
    chat_response = response.json()
    print(f"🤖 Bot response: {chat_response['message']}")
    print(f"📊 Status: {chat_response['status']}")
    
    # Step 3: Check session status
    response = requests.get(f"{BASE_URL}/api/chat/session/{session_id}/status")
    if response.status_code == 200:
        status = response.json()
        print(f"\n📋 Session Status:")
        print(f"  Collected: {status['collected_fields']}")
        print(f"  Missing: {status['missing_fields']}")
        
        # Step 4: If pax_total is missing, force fix it
        if 'pax_total' in status['missing_fields'] or not status['collected_fields'].get('pax_total'):
            print(f"\n🔧 pax_total is missing, force fixing...")
            
            fix_response = requests.post(f"{BASE_URL}/api/chat/debug/force-update/{session_id}",
                                       json={"updates": {"pax_total": 4}})
            
            if fix_response.status_code == 200:
                fix_data = fix_response.json()
                print(f"✅ Force fix applied: {fix_data['final_collected']}")
                
                # Check again
                response = requests.get(f"{BASE_URL}/api/chat/session/{session_id}/status")
                if response.status_code == 200:
                    new_status = response.json()
                    print(f"📋 Updated Status:")
                    print(f"  Collected: {new_status['collected_fields']}")
                    print(f"  Missing: {new_status['missing_fields']}")
            else:
                print(f"❌ Force fix failed: {fix_response.status_code}")
    
    return session_id

def test_parsing_directly():
    """Test the parsing endpoint directly"""
    print("\n🔍 Testing parsing directly...")
    
    message = "I wanted to travel to wayanad with three other of my friends on 2nd october to 5th october"
    
    response = requests.post(f"{BASE_URL}/api/chat/debug/parse",
                           json={"message": message})
    
    if response.status_code == 200:
        result = response.json()
        parsing_result = result["parsing_result"]
        
        print(f"✅ Parsing Status: {parsing_result['status']}")
        print(f"📊 Extracted Fields:")
        
        for key, value in parsing_result["fields"].items():
            if value is not None and value != '' and value != []:
                print(f"  {key}: {value} ({type(value).__name__})")
        
        return parsing_result["fields"]
    else:
        print(f"❌ Parsing failed: {response.status_code}")
        return None

if __name__ == "__main__":
    print("🐛 Debug Session Issue")
    print("=" * 50)
    
    # Test parsing first
    parsed_fields = test_parsing_directly()
    
    # Test full flow
    session_id = start_new_session()
    
    print(f"\n🎯 Summary:")
    print(f"- Parsed pax_total: {parsed_fields.get('pax_total') if parsed_fields else 'N/A'}")
    print(f"- Session ID: {session_id}")
    
    if session_id:
        print(f"\n💡 You can manually test the session at:")
        print(f"   http://localhost:3000")
        print(f"   Session ID: {session_id}")
