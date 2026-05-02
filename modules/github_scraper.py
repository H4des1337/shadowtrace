import requests
from datetime import datetime
from rich.console import Console

console = Console()

def scrape_github(username: str) -> dict:
    results = {
        "found": False,
        "profile": {},
        "repos": [],
        "intel": []
    }

    console.print(f"\n[bold cyan][+] GitHub OSINT:[/bold cyan] [yellow]{username}[/yellow]\n")

    headers = {
        "User-Agent": "ShadowTrace-OSINT-Tool",
        "Accept": "application/vnd.github.v3+json"
    }

    try:
        response = requests.get(f"https://api.github.com/users/{username}", headers=headers, timeout=8)

        if response.status_code == 404:
            console.print("    [red]✗ GitHub profile not found.[/red]")
            return results
        if response.status_code == 403:
            console.print("    [yellow]⚠  Rate limited.[/yellow]")
            return results

        profile = response.json()
        results["found"] = True
        results["profile"] = profile

        console.print(f"    [green]✓ Profile found[/green]")
        console.print(f"    Name        : [white]{profile.get('name', 'Not set')}[/white]")
        console.print(f"    Bio         : [white]{profile.get('bio', 'Not set')}[/white]")
        console.print(f"    Location    : [yellow]{profile.get('location', 'Not set')}[/yellow]")
        console.print(f"    Email       : [yellow]{profile.get('email', 'Not public')}[/yellow]")
        console.print(f"    Company     : [white]{profile.get('company', 'Not set')}[/white]")
        console.print(f"    Followers   : {profile.get('followers', 0)}")
        console.print(f"    Public Repos: {profile.get('public_repos', 0)}")
        console.print(f"    Created     : [white]{profile.get('created_at', '?')[:10]}[/white]")

        intel = []
        if profile.get("location"):
            intel.append(f"Location hint: '{profile['location']}'")
        if profile.get("email"):
            intel.append(f"Public email exposed: {profile['email']}")
        if profile.get("company"):
            intel.append(f"Affiliated with: {profile['company']}")
        if profile.get("twitter_username"):
            console.print(f"    Twitter/X   : [cyan]@{profile['twitter_username']}[/cyan]")
            intel.append(f"Linked Twitter/X: @{profile['twitter_username']}")
        if profile.get("blog"):
            console.print(f"    Blog/Site   : [cyan]{profile['blog']}[/cyan]")
            intel.append(f"Personal site: {profile['blog']}")

        created = profile.get("created_at", "")
        if created:
            age = datetime.now().year - int(created[:4])
            intel.append(f"Account is {age} year(s) old (since {created[:10]})")

        results["intel"] = intel

    except Exception as e:
        console.print(f"    [yellow]?  Error: {e}[/yellow]")
        return results

    # ── Repos ──
    try:
        repos_response = requests.get(
            f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated",
            headers=headers, timeout=8
        )
        if repos_response.status_code == 200:
            repos = repos_response.json()
            results["repos"] = repos

            console.print(f"\n    [bold]Top Repositories:[/bold]")
            for repo in sorted(repos, key=lambda r: r.get("stargazers_count", 0), reverse=True)[:5]:
                lang = repo.get("language") or "?"
                desc = (repo.get("description") or "")[:50]
                console.print(f"       ★ {repo.get('stargazers_count',0):<4} [{lang}] {repo['name']} — {desc}")

            languages = {}
            for repo in repos:
                lang = repo.get("language")
                if lang:
                    languages[lang] = languages.get(lang, 0) + 1

            if languages:
                lang_str = ", ".join([f"{l} ({c})" for l, c in sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]])
                console.print(f"\n    [bold]Language Fingerprint:[/bold] {lang_str}")
                results["intel"].append(f"Primary languages: {lang_str}")

            if repos:
                last = sorted(repos, key=lambda r: r.get("updated_at", ""), reverse=True)[0].get("updated_at", "")[:10]
                console.print(f"    [bold]Last Active:[/bold]    {last}")
                results["intel"].append(f"Last GitHub activity: {last}")

    except Exception as e:
        console.print(f"    [yellow]?  Could not fetch repos: {e}[/yellow]")

    if results["intel"]:
        console.print(f"\n    [bold red][ OSINT OBSERVATIONS ][/bold red]")
        for obs in results["intel"]:
            console.print(f"    [red]→[/red] {obs}")

    return results
