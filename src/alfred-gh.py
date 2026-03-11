#!/usr/bin/env python3
"""
Alfred Script Filter: Global GitHub Search
Self-contained script for searching ALL of GitHub (no org restriction)

Usage in Alfred:
  gh <query>           - Search all GitHub repos
  gh <user/repo> <submenu>  - Drill down into repo sections
"""

import sys
import json
import urllib.request
import urllib.parse

# Configuration - Global search across all of GitHub
GITHUB_API_BASE = "https://api.github.com"


def search_github(query):
    """Search repositories across all of GitHub"""
    if len(query) < 3:
        return [
            {
                "title": "Keep typing...",
                "subtitle": "Global search requires at least 3 characters",
                "valid": False,
                "icon": {"path": "icon.png"},
            }
        ]

    # Search GitHub API globally (no org restriction)
    url = f"{GITHUB_API_BASE}/search/repositories?q={urllib.parse.quote(query)}&sort=stars&per_page=20"

    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github.v3+json")
    req.add_header("User-Agent", "Alfred-GitHub-Global")

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode())
            items = data.get("items", [])

            if not items:
                return [
                    {
                        "title": "No results found",
                        "subtitle": f'No GitHub repositories matching "{query}"',
                        "valid": False,
                        "icon": {"path": "icon.png"},
                    }
                ]

            results = []
            for repo in items:
                # Format star count
                stars = repo.get("stargazers_count", 0)
                if stars >= 1000:
                    star_text = f"{stars / 1000:.1f}k★"
                else:
                    star_text = f"{stars}★" if stars > 0 else ""

                language = repo.get("language", "")
                lang_text = f"• {language}" if language else ""

                # Owner
                owner = repo.get("owner", {}).get("login", "")

                subtitle = repo.get("description") or "No description"
                if star_text or lang_text:
                    subtitle = f"{star_text} {lang_text} • {subtitle}"

                results.append(
                    {
                        "title": repo["full_name"],
                        "subtitle": subtitle,
                        "arg": repo["html_url"],
                        "autocomplete": f"{repo['full_name']} ",  # Add space for drill-down
                        "quicklookurl": repo["html_url"],
                        "icon": {"path": "icon.png"},
                        "mods": {
                            "cmd": {
                                "subtitle": f"⭐ {star_text} • Open {repo['html_url']}",
                                "arg": repo["html_url"],
                            },
                            "alt": {
                                "subtitle": f"📋 Copy URL: {repo['html_url']}",
                                "arg": repo["html_url"],
                            },
                            "shift": {
                                "subtitle": f"👤 Owner: {owner} • Updated: {repo['updated_at'][:10]}",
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
        if e.code == 403:
            return [
                {
                    "title": "⚠️ Rate Limited",
                    "subtitle": "GitHub API rate limit reached. Wait a few minutes or authenticate.",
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


def get_submenu(repo_slug, sub_query):
    """Get submenu options for a specific repository"""
    base_url = f"https://github.com/{repo_slug}"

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
        {
            "title": "Wiki",
            "subtitle": "View wiki",
            "arg": f"{base_url}/wiki",
            "icon": "📖",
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


def main():
    # Get the query from Alfred
    raw_query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""

    # Check if this is a drill-down (user/repo followed by space)
    # Format: "user/repo section"
    if "/" in raw_query and " " in raw_query:
        parts = raw_query.split(" ", 1)
        repo_slug = parts[0].strip()
        sub_query = parts[1] if len(parts) > 1 else ""

        # Only treat as submenu if the first part looks like a repo slug
        # (has exactly one slash, no spaces)
        if "/" in repo_slug and " " not in repo_slug and repo_slug.count("/") == 1:
            results = get_submenu(repo_slug, sub_query)
            print(json.dumps({"items": results}))
            return

    # Regular search mode
    query = raw_query.strip()
    results = search_github(query)
    print(json.dumps({"items": results}))


if __name__ == "__main__":
    main()
