#!/usr/bin/env python3
"""Get Slack bot name for inviting to channels"""
import os
from slack_sdk import WebClient
from dotenv import load_dotenv

load_dotenv()

slack = WebClient(token=os.getenv('SLACK_BOT_TOKEN'))
info = slack.auth_test()

print("=" * 50)
print("SLACK BOT INFORMATION")
print("=" * 50)
print(f"Bot Name: @{info.get('user')}")
print(f"Bot ID: {info.get('user_id')}")
print(f"Team: {info.get('team')}")
print("=" * 50)
print()
print("To invite this bot to blr4-mdf-presence:")
print(f"  /invite @{info.get('user')}")
print()