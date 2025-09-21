#!/usr/bin/env python3
"""
Test script for debugging AI parsing logic
"""

import sys
import os
sys.path.append('backend')

from backend.app.services.ai_orchestrator import AIOrchestrator

def test_parsing():
    """Test the parsing logic with sample messages"""
    orchestrator = AIOrchestrator()
    
    test_messages = [
        "I wanted to travel to wayanad with 5 other of my friends on 2nd october to 5th october",
        "2nd october 2025",
        "I want to visit Goa with my 3 friends from 15th December to 20th December. Budget is 8000 per person",
        "me and 4 people going to kerala for 5 days"
    ]
    
    print("Testing AI Parsing Logic")
    print("=" * 50)
    
    for i, message in enumerate(test_messages, 1):
        print(f"\nTest {i}: '{message}'")
        print("-" * 30)
        
        result = orchestrator.parse_user_message(message)
        
        print(f"Status: {result['status']}")
        print("Parsed fields:")
        
        fields = result.get('fields', {})
        for key, value in fields.items():
            print(f"  {key}: {value}")
        
        print()

if __name__ == "__main__":
    test_parsing()
