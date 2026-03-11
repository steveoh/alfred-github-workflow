#!/usr/bin/env python3
"""
Alfred Script Filter: Search UTAHUDOT Organization Repositories (SAML)
Self-contained script for searching SAML-protected utahudot org repos

Usage in Alfred:
  ghu <query>           - Search utahudot repos
  ghu <repo> <submenu>  - Drill down into repo sections
"""

import sys
import json
import urllib.request
import urllib.parse
from pathlib import Path

# Configuration - UTAH UDOT requires SAML authentication
PROFILE_NAME = "utahudot"
ORG_NAME = "utahudot"
GITHUB_API_BASE = "https://api.github.com"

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


def get_profile_token():
    """Get the token for the utah udot profile"""
    config = get_config()
    profiles = config.get("profiles", {})
    profile = profiles.get(PROFILE_NAME, {})
    return profile.get("token")


def search_org_repos(query, token):
    """Search repositories in the utah udot organization"""
    if len(query) < 2:
        return [
            {
                "title": "Keep typing...",
                "subtitle": "Search requires at least 2 characters",
                "valid": False,
                "icon": {"path": "icon.png"},
            }
        ]

    # Search GitHub API with org filter
    search_query = f"{query} org:{ORG_NAME}"
    url = f"{GITHUB_API_BASE}/search/repositories?q={urllib.parse.quote(search_query)}&sort=updated&per_page=20"

    req = urllib.request.Request(url)
    req.add_header("Authorization", f"token {token}")
    req.add_header("Accept", "application/vnd.github.v3+json")
    req.add_header("User-Agent", "Alfred-GitHub-UTAHUDOT")

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            items = data.get("items", [])

            if not items:
                return [
                    {
                        "title": f"No results in {ORG_NAME}",
                        "subtitle": f'No repositories found matching "{query}"',
                        "valid": False,
                        "icon": {"path": "icon.png"},
                    }
                ]

            results = []
            for repo in items:
                # Format star count
                stars = repo.get("stargazers_count", 0)
                star_text = f"{stars}★" if stars > 0 else ""

                language = repo.get("language", "")
                lang_text = f"• {language}" if language else ""

                # Private/Public indicator
                privacy = "🔒 Private" if repo.get("private") else "👁️ Public"

                subtitle = repo.get("description") or "No description"
                if star_text or lang_text:
                    subtitle = f"{star_text} {lang_text} • {privacy} • {subtitle}"
                else:
                    subtitle = f"{privacy} • {subtitle}"

                results.append(
                    {
                        "title": repo["name"],
                        "subtitle": subtitle,
                        "arg": repo["html_url"],
                        "autocomplete": f"{repo['name']} ",  # Add space for drill-down
                        "quicklookurl": repo["html_url"],
                        "icon": {"path": "icon.png"},
                        "mods": {
                            "cmd": {
                                "subtitle": f"Open {repo['html_url']}",
                                "arg": repo["html_url"],
                            },
                            "alt": {
                                "subtitle": f"📋 Copy URL: {repo['html_url']}",
                                "arg": repo["html_url"],
                            },
                        },
                        "text": {
                            "copy": repo["html_url"],
                            "largetype": f"{repo['full_name']}\n\n{subtitle}",
                        },
                    }
                )

            return results

    except urllib.error.HTTPError as e:
        if e.code == 401:
            return [
                {
                    "title": "❌ Authentication Failed",
                    "subtitle": "Your token may have expired. Run: ghl → Login to utahudot",
                    "valid": False,
                    "icon": {"path": "icon.png"},
                }
            ]
        elif e.code == 403:
            return [
                {
                    "title": "❌ Access Denied",
                    "subtitle": "Token not authorized for SAML. Check SSO authorization.",
                    "valid": False,
                    "icon": {"path": "icon.png"},
                }
            ]
        else:
            return [
                {
                    "title": "API Error",
                    "subtitle": f"GitHub API returned {e.code}: {e.reason}",
                    "valid": False,
                    "icon": {"path": "icon.png"},
                }
            ]
    except Exception as e:
        return [
            {
                "title": "Search Failed",
                "subtitle": str(e),
                "valid": False,
                "icon": {"path": "icon.png"},
            }
        ]


def get_submenu(repo_name, sub_query):
    """Get submenu options for a specific repository"""
    base_url = f"https://github.com/{ORG_NAME}/{repo_name}"

    # Submenu options for repository
    options = [
        {
            "title": "Code",
            "subtitle": "View repository homepage",
            "arg": base_url,
            "icon": "💻",
        },
        {
            "title": "Issues",
            "subtitle": "View open issues",
            "arg": f"{base_url}/issues",
            "icon": "🐞",
        },
        {
            "title": "Pull Requests",
            "subtitle": "View pull requests",
            "arg": f"{base_url}/pulls",
            "icon": "🔀",
        },
        {
            "title": "Actions",
            "subtitle": "View GitHub Actions workflows",
            "arg": f"{base_url}/actions",
            "icon": "▶️",
        },
        {
            "title": "Releases",
            "subtitle": "View releases",
            "arg": f"{base_url}/releases",
            "icon": "🏷️",
        },
        {
            "title": "Settings",
            "subtitle": "Repository settings",
            "arg": f"{base_url}/settings",
            "icon": "⚙️",
        },
        {
            "title": "Insights",
            "subtitle": "View insights and analytics",
            "arg": f"{base_url}/pulse",
            "icon": "📊",
        },
    ]

    results = []
    sub_lower = sub_query.lower().strip()

    for opt in options:
        # Filter by sub_query if provided
        if not sub_lower or sub_lower in opt["title"].lower():
            results.append(
                {
                    "title": opt["title"],
                    "subtitle": opt["subtitle"],
                    "arg": opt["arg"],
                    "valid": True,
                    "icon": {"type": "text", "text": opt["icon"]},
                }
            )

    return (
        results
        if results
        else [
            {
                "title": "No matching sections",
                "subtitle": f'No sections found matching "{sub_query}"',
                "valid": False,
            }
        ]
    )


def show_login_prompt():
    """Show prompt to login"""
    return [
        {
            "title": "🔐 Not Logged In",
            "subtitle": f"Type 'ghl' to login to {ORG_NAME} organization",
            "arg": "",
            "valid": False,
            "icon": {"path": "icon.png"},
        },
        {
            "title": "💡 Quick Setup",
            "subtitle": f"Or run in terminal: python3 login.py --profile {PROFILE_NAME} --saml",
            "arg": "",
            "valid": False,
            "icon": {"path": "icon.png"},
        },
    ]


def main():
    # Check if token exists
    token = get_profile_token()

    if not token:
        results = show_login_prompt()
        print(json.dumps({"items": results}))
        return

    # Get the query from Alfred
    raw_query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""

    # Check if this is a drill-down (repo name followed by space)
    # Format: "repo-name section"
    if " " in raw_query:
        parts = raw_query.split(" ", 1)
        repo_name = parts[0].strip()
        sub_query = parts[1] if len(parts) > 1 else ""

        # Only treat as submenu if the first part looks like a repo name
        # (no spaces, might have hyphens/underscores)
        if repo_name and " " not in repo_name:
            results = get_submenu(repo_name, sub_query)
            print(json.dumps({"items": results}))
            return

    # Regular search mode
    query = raw_query.strip()
    results = search_org_repos(query, token)
    print(json.dumps({"items": results}))


if __name__ == "__main__":
    main()
