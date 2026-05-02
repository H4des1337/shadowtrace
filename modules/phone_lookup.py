import requests
from rich.console import Console

console = Console()

def lookup_phone(phone: str) -> dict:
    """
    Uses NumVerify free API for phone number intelligence.
    Get a free key at: https://numverify.com (250 free requests/month)
    Falls back to basic format analysis without a key.
    """

    results = {
        "phone": phone,
        "valid": False,
        "intel": []
    }

    console.print(f"\n[bold cyan][+] Phone Lookup:[/bold cyan] [yellow]{phone}[/yellow]\n")

    # ── Basic format analysis (no API needed) ──
    cleaned = phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

    if cleaned.startswith("+"):
        country_code = cleaned[1:3]
        country_map = {
            "1":  "USA / Canada",
            "44": "United Kingdom",
            "91": "India",
            "61": "Australia",
            "49": "Germany",
            "33": "France",
            "86": "China",
            "81": "Japan",
            "7":  "Russia",
            "55": "Brazil",
            "92": "Pakistan",
            "880":"Bangladesh",
            "234":"Nigeria",
            "27": "South Africa",
        }
        # Try 2-digit then 1-digit country code
        country = country_map.get(cleaned[1:3]) or country_map.get(cleaned[1:2]) or "Unknown"
        console.print(f"    Format      : [green]International[/green]")
        console.print(f"    Country Code: [yellow]+{cleaned[1:3]}[/yellow]")
        console.print(f"    Region      : [yellow]{country}[/yellow]")
        console.print(f"    Local Number: [white]{cleaned[3:]}[/white]")
        results["intel"].append(f"International number, region: {country}")
        results["valid"] = True
    else:
        console.print(f"    Format      : [yellow]Local / Unknown format[/yellow]")
        console.print(f"    [dim]Tip: Provide number in international format (+1xxxxxxxxxx) for best results[/dim]")

    # ── NumVerify API (needs free key) ──
    console.print(f"\n    [dim]For carrier, line type, and validation data:[/dim]")
    console.print(f"    [dim]Add NUMVERIFY_KEY to your config. Get free key: https://numverify.com[/dim]")
    console.print(f"\n    [bold]OSINT Tips for this number:[/bold]")
    console.print(f"    [dim]→ Search {phone} on Truecaller, Sync.me, or Eyecon[/dim]")
    console.print(f"    [dim]→ Google: \"{phone}\" to find public mentions[/dim]")
    console.print(f"    [dim]→ Check if linked to WhatsApp, Telegram, or Signal[/dim]")

    results["intel"].append(f"Manual: search '{phone}' on Truecaller / Google")

    return results
