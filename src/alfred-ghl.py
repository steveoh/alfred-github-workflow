#!/usr/bin/env python3
"""
Alfred Script Filter: GitHub Login Management
Self-contained script for managing SAML authentication

Usage in Alfred:
  ghl                    - Show login menu
  ghl login <token>      - Save and validate SAML token
  ghl clear              - Clear saved token
  ghl status             - Show token status
"""

import sys
import json
import urllib.request
import urllib.error
import os
from pathlib import Path

# Configuration
PROFILE_NAME = "utahudot"
ORG_NAME = "utahudot"
GITHUB_API = "https://api.github.com"

# Config file location
CONFIG_DIR = Path.home() / "Library" / "Preferences" / "alfred-gh-python"
CONFIG_FILE = CONFIG_DIR / "config.json"


def get_config():
    """Load config from disk"""
    if not CONFIG_FILE.exists():
        return {}
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def get_profile():
    """Get the utahudot profile"""
    config = get_config()
    profiles = config.get("profiles", {})
    return profiles.get(PROFILE_NAME)


def set_profile(token, username):
    """Save profile to config"""
    config = get_config()
    if "profiles" not in config:
        config["profiles"] = {}

    config["profiles"][PROFILE_NAME] = {
        "token": token,
        "org": ORG_NAME,
        "username": username,
    }

    # Ensure config directory exists
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    # Save config with restricted permissions (user read/write only)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

    # Set file permissions to 0600 (user read/write only)
    os.chmod(CONFIG_FILE, 0o600)


def clear_profile():
    """Remove profile from config"""
    config = get_config()
    if "profiles" in config and PROFILE_NAME in config["profiles"]:
        del config["profiles"][PROFILE_NAME]
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=2)


def validate_token(token):
    """
    Validate token by checking user and org access
    Returns (success, username, error_message)
    """
    # Check user endpoint
    try:
        req = urllib.request.Request(
            f"{GITHUB_API}/user",
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
            },
        )
        with urllib.request.urlopen(req) as response:
            user_data = json.loads(response.read())
            username = user_data.get("login")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return False, None, "Invalid token"
        return False, None, f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return False, None, f"Error: {str(e)}"

    # Check org access
    try:
        req = urllib.request.Request(
            f"{GITHUB_API}/orgs/{ORG_NAME}/repos",
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
            },
        )
        with urllib.request.urlopen(req) as response:
            response.read()  # Just check if we can access
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return False, username, "Token expired or revoked"
        elif e.code == 403:
            return (
                False,
                username,
                "SSO not authorized - click 'Configure SSO' on your token",
            )
        elif e.code == 404:
            return False, username, f"No access to {ORG_NAME} org"
        return False, username, f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return False, username, f"Error: {str(e)}"

    return True, username, None


def show_main_menu():
    """Show the main login management menu"""
    profile = get_profile()
    has_token = profile and profile.get("token")

    items = []

    if not has_token:
        # Not logged in - show login option prominently
        items.append(
            {
                "title": f"🔐 Login to {ORG_NAME}",
                "subtitle": "Type: ghl login <paste-your-token-here>",
                "arg": "",
                "valid": False,
                "icon": {"type": "text", "text": "🔑"},
                "autocomplete": "login ",
            }
        )
        items.append(
            {
                "title": "ℹ️ Create a GitHub Personal Access Token",
                "subtitle": "1. Go to github.com/settings/tokens → Generate new token (classic)",
                "arg": "open https://github.com/settings/tokens/new",
                "valid": True,
                "icon": {"type": "text", "text": "💡"},
            }
        )
        items.append(
            {
                "title": "2. Select scopes: repo, read:org, read:user",
                "subtitle": "Generate token, then click 'Configure SSO' → Authorize for utahudot",
                "valid": False,
                "icon": {"type": "text", "text": "✓"},
            }
        )
    else:
        # Already logged in - show status and management options
        token = profile.get("token", "")
        username = profile.get("username", "Unknown")

        items.append(
            {
                "title": f"✅ Logged in as {username}",
                "subtitle": f"Organization: {ORG_NAME} • Token: {token[:10]}...{token[-4:]}",
                "valid": False,
                "icon": {"type": "text", "text": "👤"},
            }
        )
        items.append(
            {
                "title": "🔄 Refresh Token",
                "subtitle": "Type: ghl login <new-token> to update your token",
                "arg": "",
                "valid": False,
                "icon": {"type": "text", "text": "🔄"},
                "autocomplete": "login ",
            }
        )
        items.append(
            {
                "title": "🗑️ Clear Token",
                "subtitle": "Remove the saved token (you'll need to login again)",
                "arg": "clear",
                "valid": True,
                "icon": {"type": "text", "text": "🗑️"},
            }
        )

    # Always show config location
    items.append(
        {
            "title": "📁 Configuration File",
            "subtitle": f"Open config folder: {CONFIG_DIR}",
            "arg": f"open {CONFIG_DIR}",
            "valid": True,
            "icon": {"type": "text", "text": "📂"},
        }
    )

    return items


def handle_login(token):
    """Handle token validation and saving"""
    if not token or len(token) < 10:
        return {
            "items": [
                {
                    "title": "❌ Invalid Token",
                    "subtitle": "Token is too short - please paste your full GitHub Personal Access Token",
                    "valid": False,
                    "icon": {"type": "text", "text": "⚠️"},
                }
            ]
        }

    # Validate token
    success, username, error = validate_token(token)

    if success:
        # Save token
        set_profile(token, username)
        return {
            "items": [
                {
                    "title": f"✅ Login Successful!",
                    "subtitle": f"Logged in as {username} • Token saved to {ORG_NAME} profile",
                    "valid": False,
                    "icon": {"type": "text", "text": "🎉"},
                }
            ]
        }
    else:
        # Show error
        items = [
            {
                "title": "❌ Login Failed",
                "subtitle": error or "Unknown error",
                "valid": False,
                "icon": {"type": "text", "text": "⚠️"},
            }
        ]

        if "SSO not authorized" in (error or ""):
            items.append(
                {
                    "title": "💡 Fix: Authorize SSO",
                    "subtitle": "Go to github.com/settings/tokens → Configure SSO → Authorize utahudot",
                    "arg": "open https://github.com/settings/tokens",
                    "valid": True,
                    "icon": {"type": "text", "text": "🔧"},
                }
            )
        elif username:
            items.append(
                {
                    "title": f"ℹ️ Token works for user: {username}",
                    "subtitle": f"But cannot access {ORG_NAME} organization",
                    "valid": False,
                    "icon": {"type": "text", "text": "ℹ️"},
                }
            )

        return {"items": items}


def handle_clear():
    """Handle clearing the saved token"""
    profile = get_profile()
    if profile:
        clear_profile()
        return {
            "items": [
                {
                    "title": "✅ Token Cleared",
                    "subtitle": f"Removed {PROFILE_NAME} profile - use 'ghl login <token>' to login again",
                    "valid": False,
                    "icon": {"type": "text", "text": "🗑️"},
                }
            ]
        }
    else:
        return {
            "items": [
                {
                    "title": "ℹ️ No Token to Clear",
                    "subtitle": "You're not currently logged in",
                    "valid": False,
                    "icon": {"type": "text", "text": "ℹ️"},
                }
            ]
        }


def show_status():
    """Show detailed status information"""
    profile = get_profile()

    items = []

    if profile:
        token = profile.get("token", "")
        org = profile.get("org", "")
        username = profile.get("username", "Unknown")

        items.append(
            {
                "title": f"Profile: {PROFILE_NAME}",
                "subtitle": f"Status: ✅ Configured",
                "valid": False,
                "icon": {"type": "text", "text": "📋"},
            }
        )
        items.append(
            {
                "title": f"User: {username}",
                "subtitle": f"Organization: {org}",
                "valid": False,
                "icon": {"type": "text", "text": "👤"},
            }
        )
        items.append(
            {
                "title": f"Token",
                "subtitle": f"{token[:15]}...{token[-10:]} (click to copy)",
                "arg": "",
                "valid": False,
                "icon": {"type": "text", "text": "🔑"},
                "text": {"copy": token, "largetype": token},
            }
        )
    else:
        items.append(
            {
                "title": "No Profile Configured",
                "subtitle": f"Type: ghl login <token> to authenticate",
                "valid": False,
                "icon": {"type": "text", "text": "❌"},
                "autocomplete": "login ",
            }
        )

    items.append(
        {
            "title": f"Config File",
            "subtitle": f"{CONFIG_FILE} ({'exists' if CONFIG_FILE.exists() else 'not created yet'})",
            "arg": f"open {CONFIG_DIR}",
            "valid": True,
            "icon": {"type": "text", "text": "📁"},
        }
    )

    return items


def main():
    # Get the query from Alfred
    query = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else ""

    # Parse command and arguments
    parts = query.split(None, 1)
    command = parts[0].lower() if parts else ""
    args = parts[1] if len(parts) > 1 else ""

    # Handle commands
    if command == "login":
        if args:
            # User provided token: ghl login <token>
            result = handle_login(args)
        else:
            # Just typed "ghl login" - show prompt
            result = {
                "items": [
                    {
                        "title": "Paste Your GitHub Token",
                        "subtitle": "Type your Personal Access Token after 'ghl login '",
                        "valid": False,
                        "icon": {"type": "text", "text": "🔑"},
                    },
                    {
                        "title": "Don't have a token?",
                        "subtitle": "Click to create one at github.com/settings/tokens",
                        "arg": "open https://github.com/settings/tokens/new",
                        "valid": True,
                        "icon": {"type": "text", "text": "🌐"},
                    },
                ]
            }
    elif command == "clear":
        result = handle_clear()
    elif command == "status":
        result = {"items": show_status()}
    else:
        # Default: show main menu
        result = {"items": show_main_menu()}

    print(json.dumps(result))


if __name__ == "__main__":
    main()
