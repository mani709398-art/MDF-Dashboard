#!/usr/bin/env python3
"""Check which channels the bot has access to"""
import os
from slack_sdk import WebClient
from dotenv import load_dotenv

load_dotenv()

slack = WebClient(token=os.getenv('SLACK_BOT_TOKEN'))

print("=" * 60)
print("CHANNELS THE BOT IS A MEMBER OF:")
print("=" * 60)

try:
    channels = slack.users_conversations(types='public_channel,private_channel')
    for c in channels['channels']:
        print(f"  - {c['name']} ({c['id']})")
    
    print("=" * 60)
    print(f"Total: {len(channels['channels'])} channels")
    
    # Check if blr4-mdf-presence is in the list
    blr4_found = any(c['id'] == 'C03FYMHAMNJ' for c in channels['channels'])
    print()
    if blr4_found:
        print("✅ blr4-mdf-presence (C03FYMHAMNJ) - BOT HAS ACCESS")
    else:
        print("❌ blr4-mdf-presence (C03FYMHAMNJ) - NOT IN LIST")
        print("   Bot needs to be added to this channel")

except Exception as e:
    print(f"Error: {e}")