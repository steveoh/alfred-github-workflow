# Alfred GitHub Search

Search GitHub repositories from Alfred with organization-specific keywords and SAML SSO support.

## What This Does

This Alfred workflow provides fast keyboard-driven access to GitHub repositories across different scopes:

- **Global search** across all of GitHub
- **Organization-specific search** for public organizations
- **SAML-protected organization search** with secure token management
- **Direct navigation** to repository sections (Issues, PRs, Actions, Wiki, Settings)

Unlike generic GitHub search workflows, this tool handles the complexity of SAML-protected enterprise organizations whilst maintaining a simple, unified search experience.

## Features

| Keyword | Scope | Authentication | Use Case |
|---------|-------|----------------|----------|
| `gh` | All GitHub | None (60 req/hr) | Find popular public repos |
| `gha` | agrc organization | None | Search public org repos |
| `ghu` | utahudot organization | SAML token required | Search enterprise SAML org |
| `ghl` | Login management | N/A | Manage SAML authentication |

**All scripts are self-contained** - no external dependencies, no npm packages, just Python 3 standard library.

## Quick Start

If you already have the workflow installed:

1. **Search globally**: Type `gh react` to find React repositories
2. **Search agrc**: Type `gha gis` to search within the agrc organization
3. **Set up utahudot access**:
   - Type `ghl` → Select "How to get a SAML token"
   - Create token at GitHub → Configure SSO → Authorize utahudot
   - Type `ghl login <paste-token>` → Token validated and saved
4. **Search utahudot**: Type `ghu atlas` to search the SAML-protected organization

Press `↵` to open repository in browser, or `→` to drill into Issues/PRs/Actions/Wiki/Settings.

## 🔒 Security

This workflow handles GitHub authentication tokens. Please observe these security practices:

### Token Security

- **Tokens are stored locally** at `~/Library/Preferences/alfred-gh-python/config.json`
- **File permissions are restricted** to your user account only (chmod 0600)
- **Never commit** the config file to git (already in .gitignore)
- **Use least-privilege tokens**: Only grant required scopes (repo, read:org, read:user)
- **Rotate tokens regularly**: Generate new tokens every 90 days
- **Revoke immediately** if compromised at https://github.com/settings/tokens

## Setup Instructions

### Prerequisites

- Alfred 4+ with Powerpack
- Python 3 (ships with macOS)
- GitHub account with access to organizations you want to search

### Installation

1. **Create the Alfred workflow**:
   - Open Alfred Preferences → Workflows → `+` → Blank Workflow
   - Name: "GitHub Search"
   - Bundle ID: `com.your-name.github-search`

2. **Add the four Script Filters**:

#### Script Filter 1: Global Search (`gh`)

- **Keyword**: `gh`
- **Title**: "Search GitHub"
- **Placeholder**: "Search all GitHub repositories..."
- **Script**: `/usr/bin/python3` with script content from `src/alfred-gh.py`
- **Action**: Connect to "Open URL"

#### Script Filter 2: AGRC Organization (`gha`)

- **Keyword**: `gha`
- **Title**: "Search AGRC"
- **Placeholder**: "Search agrc repositories..."
- **Script**: `/usr/bin/python3` with script content from `src/alfred-gha.py`
- **Action**: Connect to "Open URL"

#### Script Filter 3: UTAHUDOT Organization (`ghu`)

- **Keyword**: `ghu`
- **Title**: "Search UTAHUDOT"
- **Placeholder**: "Search utahudot repositories..."
- **Script**: `/usr/bin/python3` with script content from `src/alfred-ghu.py`
- **Action**: Connect to "Open URL"

#### Script Filter 4: Login Management (`ghl`)

- **Keyword**: `ghl`
- **Title**: "GitHub Login"
- **Placeholder**: "Manage SAML authentication..."
- **Script**: `/usr/bin/python3` with script content from `src/alfred-ghl.py`
- **Action**: Connect to "Run Script" with:
  - Language: `/bin/bash`
  - Script: `eval "$1"`

### SAML Authentication Setup

To access SAML-protected organizations (like utahudot):

1. Type `ghl` in Alfred
2. Select "ℹ️ How to get a SAML token" (opens GitHub settings)
3. Create a Personal Access Token (classic) with these scopes:
   - `repo` (Full control of private repositories)
   - `read:org` (Read org and team membership)
   - `read:user` (Read user profile data)
4. **Critical**: After generating the token, click "Configure SSO"
5. Click "Authorize" next to the utahudot organization
6. Copy the token
7. In Alfred, type `ghl login <paste-token-here>`
8. Press `↵` - the token will be validated and saved

Your token is stored securely at `~/Library/Preferences/alfred-gh-python/config.json`.

## Usage

### Global Search (`gh`)

Search all public GitHub repositories, sorted by stars:

```
gh react          → Find React repositories
gh machine learning → Find ML projects
gh rust cli       → Find Rust CLI tools
```

- Results sorted by star count (most popular first)
- No authentication required
- Rate limit: 60 requests per hour

### Organization Search (`gha`, `ghu`)

Search within a specific organization:

```
gha gis           → Search agrc for GIS projects
ghu atlas         → Search utahudot for Atlas projects
```

- `gha` (agrc) - Public organization, no auth required
- `ghu` (utahudot) - SAML organization, requires `ghl login` first
- Results include private repos you have access to

### Repository Navigation

After searching, press `→` on any result to access:

- **Issues** - View and search repository issues
- **Pull Requests** - View open and merged PRs
- **Actions** - Check CI/CD workflows
- **Wiki** - Access repository documentation
- **Settings** - Jump to repository settings

Press `↵` to open the selected section in your browser.

### Login Management (`ghl`)

Manage SAML authentication tokens:

```
ghl               → Show login status and menu
ghl login <token> → Validate and save new token
ghl status        → Check current authentication
ghl clear         → Remove saved token
```

**Error handling**: If your `ghu` search shows a login prompt, your token has expired or lost SSO authorization. Run `ghl login <new-token>` to refresh.

## Workflow Architecture

### Script Filter Flow

```mermaid
graph TB
    User([User types in Alfred])

    User -->|"gh query"| GH[Global Search<br/>alfred-gh.py]
    User -->|"gha query"| GHA[AGRC Search<br/>alfred-gha.py]
    User -->|"ghu query"| GHU[UTAHUDOT Search<br/>alfred-ghu.py]
    User -->|"ghl command"| GHL[Login Manager<br/>alfred-ghl.py]

    GH --> API1[GitHub API<br/>Unauthenticated]
    GHA --> API2[GitHub API<br/>Public Org]
    GHU --> Config{Config File}
    GHL --> Config

    Config -->|Token exists| API3[GitHub API<br/>SAML Authenticated]
    Config -->|No token| Prompt[Show login prompt]

    API1 --> Results[Alfred Results]
    API2 --> Results
    API3 --> Results
    Prompt --> Results

    Results -->|Select item| OpenURL[Open URL Action]
    GHL -->|Open settings| RunScript[Run Script Action<br/>eval command]

    OpenURL --> Browser[Open in Browser]
    RunScript --> Browser

    style GH fill:#e1f5ff
    style GHA fill:#e1f5ff
    style GHU fill:#fff3e1
    style GHL fill:#f3e1ff
    style Config fill:#ffe1e1
```

### SAML Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant Alfred as Alfred (ghl)
    participant GitHub as GitHub API
    participant Config as Config File

    User->>Alfred: ghl
    Alfred->>Config: Check for token
    Config-->>Alfred: No token found
    Alfred->>User: Show login instructions

    User->>GitHub: Create PAT with scopes
    GitHub->>User: Token generated
    User->>GitHub: Configure SSO → Authorize utahudot
    GitHub->>User: SSO authorized

    User->>Alfred: ghl login ghp_xxxxx
    Alfred->>GitHub: GET /user (validate token)
    GitHub-->>Alfred: ✓ Valid - user: me
    Alfred->>GitHub: GET /orgs/utahudot/repos (check SSO)
    GitHub-->>Alfred: ✓ Authorized
    Alfred->>Config: Save token + username
    Alfred->>User: ✅ Login successful

    User->>Alfred: ghu atlas
    Alfred->>Config: Get token
    Config-->>Alfred: ghp_xxxxx
    Alfred->>GitHub: Search org:utahudot atlas
    GitHub-->>Alfred: Results
    Alfred->>User: Display repositories
```

### Configuration Storage

The workflow uses a shared configuration file at:
```
~/Library/Preferences/alfred-gh-python/config.json
```

Structure:
```json
{
  "profiles": {
    "utahudot": {
      "token": "ghp_xxxxx",
      "org": "utahudot",
      "username": "me"
    }
  }
}
```

This allows multiple SAML organizations to coexist (future extension point).

## Why This Architecture?

**Self-contained scripts**: Each Alfred Script Filter can only run one script file. By making each script fully self-contained (no imports, inline config reading), the workflow is trivial to install - just paste the script content into Alfred.

**Shared config file**: All scripts read from the same JSON config, providing unified authentication across organization searches whilst keeping each script independent.

**Profile-based tokens**: SAML tokens are scoped to specific organizations. The profile structure (`profiles.utahudot.token`) allows different tokens for different organizations, supporting complex enterprise authentication scenarios.

**No external dependencies**: Using only Python standard library (urllib, json, pathlib) means the workflow runs immediately on any macOS system with Python 3 - no pip install, no npm, no build step.

**Login management as a script filter**: Rather than shelling out to terminal commands (which requires files on disk), `ghl` handles token input directly through Alfred's interface. This makes the workflow shareable - no absolute paths, no machine-specific configuration.

**Separation of concerns**: Each keyword serves one purpose:
- `gh`/`gha`/`ghu` - Search (action-oriented, working)
- `ghl` - Authentication (support task, separated from search flow)

This prevents authentication complexity from polluting the search experience.

## Troubleshooting

### "Invalid token" error when using `ghu`

**Cause**: Token is valid but hasn't been SSO-authorized for utahudot.

**Fix**:
1. Go to https://github.com/settings/tokens
2. Find your token
3. Click "Configure SSO"
4. Click "Authorize" for utahudot organization
5. Run `ghl login <same-token>` to re-validate

### "401 Unauthorized" after token worked before

**Cause**: Token was revoked or expired.

**Fix**: Generate a new token and run `ghl login <new-token>`

### Rate limiting on `gh` searches

**Cause**: Unauthenticated requests limited to 60/hour.

**Solution**: `gh` intentionally uses no authentication to avoid token management complexity. For heavy usage, use organization-specific searches (`gha`, `ghu`) which have higher limits.

### `ghl` doesn't open GitHub settings

**Cause**: Run Script action not configured correctly.

**Fix**: Ensure Run Script action uses:
- Language: `/bin/bash`
- Script: `eval "$1"`
- With input as: **argv** (not "as {query}")

## Customization

### Adding Another Organization

To add a new organization (e.g., `my-org`):

1. Copy `src/alfred-gha.py` to `src/alfred-my-org.py`
2. Change `ORG_NAME = "agrc"` to `ORG_NAME = "my-org"`
3. If SAML-protected, use `alfred-ghu.py` as template and change `PROFILE_NAME`
4. Add new Script Filter in Alfred with keyword `ghm` (or your choice)
5. Paste your modified script

### Changing Rate Limits

Edit the search functions in each script - increase the `per_page` parameter or add pagination handling.

### Custom Repository Attributes

Modify the `format_results()` function in each script to show different metadata (language, description, last updated, etc.).

## Sharing This Workflow

To share with colleagues:

1. Export the workflow from Alfred (right-click → Export)
2. Share the `.alfredworkflow` file
3. Recipients import it (double-click the file)
4. For SAML organizations, each user runs `ghl login <their-token>`

**No machine-specific paths** - everything uses `~/Library/Preferences/alfred-gh-python/config.json` which works on any Mac.

## License

MIT - Use freely, modify as needed, share with attribution.

## Credits

Built for practitioners who need fast, keyboard-driven access to multiple GitHub organizations with varying authentication requirements.

---

**Need help?** Open an issue or check the inline documentation in each script file.
