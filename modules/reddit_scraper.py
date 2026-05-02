import requests
from rich.console import Console

console = Console()

def scrape_reddit(username: str) -> dict:
    results = {
        "found": False,
        "profile": {},
        "posts": [],
        "intel": []
    }

    console.print(f"\n[bold cyan][+] Reddit OSINT:[/bold cyan] [yellow]{username}[/yellow]\n")

    headers = {
        "User-Agent": "ShadowTrace-OSINT-Tool:v1"
    }

    # ── Profile ──
    try:
        response = requests.get(
            f"https://www.reddit.com/user/{username}/about.json",
            headers=headers, timeout=8
        )

        if response.status_code == 404:
            console.print("    [red]✗ Reddit account not found.[/red]")
            return results
        if response.status_code in (403, 429):
            console.print(f"    [yellow]⚠  Blocked by Reddit (status {response.status_code}).[/yellow]")
            return results

        data = response.json().get("data", {})
        results["found"] = True
        results["profile"] = data

        created_ts = data.get("created_utc", 0)
        from datetime import datetime
        created_date = datetime.utcfromtimestamp(created_ts).strftime("%Y-%m-%d") if created_ts else "?"
        age_years = (datetime.utcnow().timestamp() - created_ts) / (365.25 * 24 * 3600) if created_ts else 0

        console.print(f"    [green]✓ Account found[/green]")
        console.print(f"    Username    : [white]u/{data.get('name', username)}[/white]")
        console.print(f"    Karma       : [white]{data.get('total_karma', 0):,}[/white]  (link: {data.get('link_karma',0):,} | comment: {data.get('comment_karma',0):,})")
        console.print(f"    Created     : [yellow]{created_date}[/yellow] ({age_years:.1f} years ago)")
        console.print(f"    Verified    : {'[green]Yes[/green]' if data.get('verified') else '[red]No[/red]'}")
        console.print(f"    Premium     : {'[green]Yes[/green]' if data.get('is_gold') else 'No'}")

        intel = [
            f"Account age: {age_years:.1f} years (since {created_date})",
            f"Total karma: {data.get('total_karma', 0):,}"
        ]
        if data.get("subreddit", {}).get("public_description"):
            desc = data["subreddit"]["public_description"]
            console.print(f"    Bio         : [white]{desc}[/white]")
            intel.append(f"Bio: {desc}")

        results["intel"] = intel

    except Exception as e:
        console.print(f"    [yellow]?  Error: {e}[/yellow]")
        return results

    # ── Recent Posts & Comments ──
    try:
        posts_response = requests.get(
            f"https://www.reddit.com/user/{username}/overview.json?limit=25",
            headers=headers, timeout=8
        )

        if posts_response.status_code == 200:
            posts = posts_response.json().get("data", {}).get("children", [])
            results["posts"] = posts

            subreddits = {}
            for post in posts:
                sub = post["data"].get("subreddit", "")
                if sub:
                    subreddits[sub] = subreddits.get(sub, 0) + 1

            if subreddits:
                sorted_subs = sorted(subreddits.items(), key=lambda x: x[1], reverse=True)
                sub_str = ", ".join([f"r/{s} ({c})" for s, c in sorted_subs[:8]])
                console.print(f"\n    [bold]Most Active Subreddits:[/bold]")
                console.print(f"    {sub_str}")
                results["intel"].append(f"Active in: {sub_str}")

            # Show recent activity sample
            console.print(f"\n    [bold]Recent Activity (last 5):[/bold]")
            for post in posts[:5]:
                d = post["data"]
                kind = "POST" if post["kind"] == "t3" else "COMMENT"
                sub = d.get("subreddit", "?")
                title = (d.get("title") or d.get("body") or "")[:60]
                console.print(f"       [{kind}] r/{sub} — {title}")

    except Exception as e:
        console.print(f"    [yellow]?  Could not fetch activity: {e}[/yellow]")

    if results["intel"]:
        console.print(f"\n    [bold red][ OSINT OBSERVATIONS ][/bold red]")
        for obs in results["intel"]:
            console.print(f"    [red]→[/red] {obs}")

    return results
