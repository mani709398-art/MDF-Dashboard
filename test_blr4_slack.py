#!/usr/bin/env python3
"""Quick test to verify BLR4 Slack channel access"""
import os
from slack_sdk import WebClient
from dotenv import load_dotenv

load_dotenv()

def test_blr4_channel():
    """Test reading from blr4-mdf-presence channel"""
    token = os.getenv('SLACK_BOT_TOKEN')
    if not token:
        print("❌ SLACK_BOT_TOKEN not found in .env file")
        return False
    
    print(f"✅ Token found: {token[:15]}...")
    
    slack = WebClient(token=token)
    channel_id = 'C03FYMHAMNJ'  # blr4-mdf-presence
    
    try:
        print(f"\n📡 Attempting to read from BLR4 channel (ID: {channel_id})...")
        result = slack.conversations_history(channel=channel_id, limit=10)
        messages = result.get('messages', [])
        
        print(f"✅ Successfully connected to blr4-mdf-presence!")
        print(f"📧 Found {len(messages)} recent messages\n")
        
        if messages:
            print("=" * 60)
            print("RECENT MESSAGES (last 10):")
            print("=" * 60)
            for i, msg in enumerate(messages[:10], 1):
                text = msg.get('text', 'No text')[:100]
                print(f"{i}. {text}")
            print("=" * 60)
        else:
            print("⚠️ No messages found in the channel")
        
        return True
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error accessing channel: {error_msg}")
        
        if 'not_in_channel' in error_msg:
            print("\n⚠️ The bot is not a member of blr4-mdf-presence channel!")
            print("💡 Solution: Add the bot to the channel:")
            print("   1. Go to blr4-mdf-presence channel in Slack")
            print("   2. Type /invite @YourBotName")
            print("   3. Or click channel settings → Integrations → Add apps")
        elif 'channel_not_found' in error_msg:
            print("\n⚠️ Channel not found! Check if the channel ID is correct.")
        elif 'invalid_auth' in error_msg:
            print("\n⚠️ Invalid token! Check your SLACK_BOT_TOKEN in .env file")
        
        return False

if __name__ == '__main__':
    print("=" * 60)
    print("BLR4 Slack Channel Test")
    print("=" * 60)
    test_blr4_channel()