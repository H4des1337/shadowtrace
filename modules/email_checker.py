import requests
from rich.console import Console
from rich.table import Table

console = Console()

def check_email(email: str, api_key: str = None) -> dict:
    results = {
        "email": email,
        "breaches": [],
        "error": None
    }

    console.print(f"\n[bold cyan][+] Checking email:[/bold cyan] [yellow]{email}[/yellow]\n")

    headers = {"User-Agent": "ShadowTrace-OSINT-Tool"}
    if api_key:
        headers["hibp-api-key"] = api_key

    # ── Breach Check ──
    try:
        response = requests.get(
            f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}?truncateResponse=false",
            headers=headers, timeout=8
        )

        if response.status_code == 200:
            breaches = response.json()
            results["breaches"] = breaches
            console.print(f"    [bold red]⚠  Found in {len(breaches)} breach(es):[/bold red]\n")

            table = Table(show_header=True, header_style="bold magenta")
            table.add_column("Breach Name", style="red")
            table.add_column("Year", justify="center")
            table.add_column("Data Exposed", style="yellow")
            table.add_column("Verified", justify="center")

            for b in breaches:
                data_types = ", ".join(b.get("DataClasses", [])[:4])
                if len(b.get("DataClasses", [])) > 4:
                    data_types += "..."
                table.add_row(
                    b.get("Name", "Unknown"),
                    str(b.get("BreachDate", "?"))[:4],
                    data_types,
                    "✓" if b.get("IsVerified") else "✗"
                )
            console.print(table)

        elif response.status_code == 404:
            console.print("    [green]✓ No breaches found for this email.[/green]")

        elif response.status_code == 401:
            console.print("    [yellow]⚠  HIBP API key missing or invalid.[/yellow]")
            console.print("    [dim]Get a key at: https://haveibeenpwned.com/API/Key[/dim]")
            results["error"] = "no_api_key"

        elif response.status_code == 429:
            console.print("    [yellow]⚠  Rate limited. Wait and retry.[/yellow]")
            results["error"] = "rate_limited"

    except requests.exceptions.Timeout:
        console.print("    [yellow]?  Request timed out.[/yellow]")
        results["error"] = "timeout"
    except requests.exceptions.ConnectionError:
        console.print("    [yellow]?  Connection error.[/yellow]")
        results["error"] = "connection_error"

    # ── Domain Exposure (no API key needed) ──
    domain = email.split("@")[-1]
    console.print(f"\n    [bold]Domain exposure check:[/bold] [yellow]{domain}[/yellow]")

    try:
        domain_response = requests.get(
            f"https://haveibeenpwned.com/api/v3/breaches?domain={domain}",
            headers={"User-Agent": "ShadowTrace-OSINT-Tool"}, timeout=8
        )
        if domain_response.status_code == 200:
            domain_breaches = domain_response.json()
            if domain_breaches:
                console.print(f"    [red]⚠  Domain found in {len(domain_breaches)} breach(es)[/red]")
                for b in domain_breaches[:3]:
                    console.print(f"       - {b['Name']} ({str(b['BreachDate'])[:4]})")
                if len(domain_breaches) > 3:
                    console.print(f"       [dim]...and {len(domain_breaches)-3} more[/dim]")
            else:
                console.print("    [green]✓ Domain not found in any known breach.[/green]")
    except Exception:
        console.print("    [yellow]?  Could not check domain.[/yellow]")

    return results
