import requests
import json
from rich.console import Console

console = Console()

# Strategy per platform:
#   "status"  → trust HTTP status code only (site returns clean 404)
#   "body"    → check response body for a known not-found string
#   "api"     → hit an API endpoint, check body (most reliable)
#   "skip"    → site reliably blocks scrapers, skip entirely

PLATFORMS = {
    "GitHub": {
        "url": "https://github.com/{}",
        "not_found": "Not Found",
        "method": "body",
        "display_url": "https://github.com/{}",
    },
    "Reddit": {
        # Old JSON API — more reliable than /about.json which now 403s
        "url": "https://www.reddit.com/user/{}.json?raw_json=1",
        "not_found": "\"error\": 404",
        "method": "body",
        "display_url": "https://www.reddit.com/user/{}",
        "extra_headers": {
            "Accept": "application/json",
        }
    },
    "Instagram": {
        # Private API — returns 404 cleanly for missing users
        "url": "https://i.instagram.com/api/v1/users/web_profile_info/?username={}",
        "not_found": None,
        "method": "status",
        "display_url": "https://www.instagram.com/{}",
        "extra_headers": {
            "X-IG-App-ID": "936619743392459"
        }
    },
    "TikTok": {
        # Use their web API — returns userInfo with empty id for missing users
        "url": "https://www.tiktok.com/api/user/detail/?uniqueId={}&aid=1988",
        "not_found": "\"uid\":\"\"",   # empty uid = user doesn't exist
        "method": "body",
        "display_url": "https://www.tiktok.com/@{}",
        "extra_headers": {
            "Referer": "https://www.tiktok.com/",
        }
    },
    "Twitch": {
        # Twitch GQL API — most reliable way to check existence
        "url": "https://gql.twitch.tv/gql",
        "not_found": "\"login\":null",
        "method": "gql",   # special handler below
        "display_url": "https://www.twitch.tv/{}",
        "extra_headers": {
            "Client-Id": "kimne78kx3ncx6brgo4mv6wki5h1ko",  # public Twitch web client ID
            "Content-Type": "application/json",
        }
    },
    "Pinterest": {
        "url": "https://www.pinterest.com/{}",
        "not_found": "User not found",
        "method": "body",
        "display_url": "https://www.pinterest.com/{}",
    },
    "SoundCloud": {
        "url": "https://soundcloud.com/{}",
        "not_found": "We can't find that user",
        "method": "body",
        "display_url": "https://soundcloud.com/{}",
    },
    "Pastebin": {
        "url": "https://pastebin.com/u/{}",
        "not_found": "Not Found (#404)",
        "method": "body",
        "display_url": "https://pastebin.com/u/{}",
    },
    "HackerNews": {
        "url": "https://hacker-news.firebaseio.com/v0/user/{}.json",
        "not_found": "null",
        "method": "body",
        "display_url": "https://news.ycombinator.com/user?id={}",
    },
    "Dev.to": {
        "url": "https://dev.to/{}",
        "not_found": "404",
        "method": "body",
        "display_url": "https://dev.to/{}",
    },
    "Keybase": {
        "url": "https://keybase.io/{}",
        "not_found": "Not found",
        "method": "body",
        "display_url": "https://keybase.io/{}",
    },
    "GitLab": {
        "url": "https://gitlab.com/{}",
        "not_found": "The page you're looking for could not be found",
        "method": "body",
        "display_url": "https://gitlab.com/{}",
    },
    "Bitbucket": {
        "url": "https://bitbucket.org/{}",
        "not_found": "We couldn't find what you're looking for",
        "method": "body",
        "display_url": "https://bitbucket.org/{}",
    },
    "Kaggle": {
        # Use their meta API — returns 404 for missing users
        "url": "https://www.kaggle.com/api/v1/users/{}",
        "not_found": None,
        "method": "status",
        "display_url": "https://www.kaggle.com/{}",
    },
    "Linktree": {
        "url": "https://linktr.ee/{}",
        "not_found": "Sorry, this page isn't available",
        "method": "body",
        "display_url": "https://linktr.ee/{}",
    },
    "Gravatar": {
        "url": "https://en.gravatar.com/{}",
        "not_found": "404",
        "method": "body",
        "display_url": "https://en.gravatar.com/{}",
    },
    "DockerHub": {
        "url": "https://hub.docker.com/u/{}",
        "not_found": "404",
        "method": "body",
        "display_url": "https://hub.docker.com/u/{}",
    },
}

# Sites that consistently block scrapers — mark as unverifiable, don't waste time
BLOCKED_SITES = {"Medium", "Replit", "Fiverr"}


def check_username(username: str) -> dict:
    results = {
        "found": [],
        "not_found": [],
        "errors": [],
        "blocked": []
    }

    base_headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    console.print(f"\n[bold cyan][+] Checking username:[/bold cyan] [yellow]{username}[/yellow]\n")

    for platform, config in PLATFORMS.items():

        # Skip known blocked sites upfront
        if platform in BLOCKED_SITES:
            results["blocked"].append(platform)
            console.print(f"    [dim]~[/dim] {platform:<15} (skipped — blocks all scanners)")
            continue

        url = config["url"].format(username)
        display_url = config["display_url"].format(username)
        not_found_text = config.get("not_found")
        method = config.get("method", "body")
        headers = {**base_headers, **config.get("extra_headers", {})}

        try:
            # Special handler for Twitch GraphQL
            if method == "gql":
                payload = json.dumps([{
                    "operationName": "GetUserID",
                    "variables": {"login": username},
                    "query": "query GetUserID($login: String!) { user(login: $login) { login } }"
                }])
                response = requests.post(url, data=payload, headers=headers, timeout=6)
            else:
                response = requests.get(url, headers=headers, timeout=6, allow_redirects=True)

            # Clean 404 — not found
            if response.status_code == 404:
                results["not_found"].append(platform)
                console.print(f"    [red]✗[/red] {platform}")
                continue

            # Site is blocking us
            if response.status_code == 403:
                results["blocked"].append(platform)
                console.print(f"    [dim]~[/dim] {platform:<15} (blocked — cannot verify)")
                continue

            # Status-only mode
            if method == "status":
                if response.status_code == 200:
                    results["found"].append({"platform": platform, "url": display_url})
                    console.print(f"    [green]✓[/green] {platform:<15} → {display_url}")
                else:
                    results["not_found"].append(platform)
                    console.print(f"    [red]✗[/red] {platform}")
                continue

            # Body / GQL / API mode — check content
            if not_found_text and not_found_text.lower() in response.text.lower():
                results["not_found"].append(platform)
                console.print(f"    [red]✗[/red] {platform}")
                continue

            if response.status_code == 200:
                results["found"].append({"platform": platform, "url": display_url})
                console.print(f"    [green]✓[/green] {platform:<15} → {display_url}")
            else:
                results["errors"].append(platform)
                console.print(f"    [yellow]?[/yellow] {platform:<15} (status {response.status_code})")

        except requests.exceptions.Timeout:
            results["errors"].append(platform)
            console.print(f"    [yellow]?[/yellow] {platform:<15} (timeout)")

        except requests.exceptions.ConnectionError:
            results["errors"].append(platform)
            console.print(f"    [yellow]?[/yellow] {platform:<15} (connection error)")

    return results
