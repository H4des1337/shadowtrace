import argparse
import os
import json
from datetime import datetime
from rich.console import Console
from rich.panel import Panel

from modules.username_checker import check_username
from modules.email_checker import check_email
from modules.github_scraper import scrape_github
from modules.reddit_scraper import scrape_reddit
from modules.phone_lookup import lookup_phone
from modules.exif_extractor import extract_exif

console = Console()

BANNER = """[bold red]
███████╗██╗  ██╗ █████╗ ██████╗  ██████╗ ██╗    ██╗
██╔════╝██║  ██║██╔══██╗██╔══██╗██╔═══██╗██║    ██║
███████╗███████║███████║██║  ██║██║   ██║██║ █╗ ██║
╚════██║██╔══██║██╔══██║██║  ██║██║   ██║██║███╗██║
███████║██║  ██║██║  ██║██████╔╝╚██████╔╝╚███╔███╔╝[/bold red]
[bold white]        SHADOWTRACE — Digital Footprint Scanner[/bold white]
[dim]        For ethical OSINT and security awareness only.[/dim]
"""

def parse_args():
    parser = argparse.ArgumentParser(description="ShadowTrace — Digital Footprint OSINT Tool")
    parser.add_argument("--username",  "-u", type=str, help="Username to scan across platforms")
    parser.add_argument("--email",     "-e", type=str, help="Email to check for breaches")
    parser.add_argument("--phone",     "-p", type=str, help="Phone number to look up (+country code)")
    parser.add_argument("--image",     "-i", type=str, help="Image path or URL to extract EXIF from")
    parser.add_argument("--hibp-key",        type=str, help="HaveIBeenPwned API key")
    parser.add_argument("--output",    "-o", type=str, help="Custom report filename")
    parser.add_argument("--no-github",       action="store_true", help="Skip GitHub scrape")
    parser.add_argument("--no-reddit",       action="store_true", help="Skip Reddit scrape")
    return parser.parse_args()


def save_report(args, all_results: dict, output_path: str = None) -> str:
    os.makedirs("reports", exist_ok=True)

    target = args.username or args.email or args.phone or "scan"
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"reports/{target}_{timestamp}.txt"

    with open(output_path, "w") as f:
        f.write("=" * 60 + "\n")
        f.write("SHADOWTRACE — Digital Footprint Report\n")
        f.write(f"Target    : {target}\n")
        f.write(f"Scan Time : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        # Username results
        if "username" in all_results:
            r = all_results["username"]
            f.write(f"[USERNAME SCAN] — {len(r['found'])} platform(s) found\n")
            f.write("-" * 40 + "\n")
            for item in r["found"]:
                f.write(f"  ✓ {item['platform']:<15} → {item['url']}\n")
            if r.get("blocked"):
                f.write(f"\n  Blocked/Unverifiable: {', '.join(r['blocked'])}\n")
            f.write("\n")

        # GitHub intel
        if "github" in all_results:
            r = all_results["github"]
            if r.get("found"):
                f.write("[GITHUB OSINT]\n")
                f.write("-" * 40 + "\n")
                p = r["profile"]
                f.write(f"  Name     : {p.get('name', 'Not set')}\n")
                f.write(f"  Location : {p.get('location', 'Not set')}\n")
                f.write(f"  Email    : {p.get('email', 'Not public')}\n")
                f.write(f"  Company  : {p.get('company', 'Not set')}\n")
                for obs in r.get("intel", []):
                    f.write(f"  → {obs}\n")
                f.write("\n")

        # Reddit intel
        if "reddit" in all_results:
            r = all_results["reddit"]
            if r.get("found"):
                f.write("[REDDIT OSINT]\n")
                f.write("-" * 40 + "\n")
                for obs in r.get("intel", []):
                    f.write(f"  → {obs}\n")
                f.write("\n")

        # Email results
        if "email" in all_results:
            r = all_results["email"]
            f.write(f"[EMAIL BREACH CHECK] — {r['email']}\n")
            f.write("-" * 40 + "\n")
            if r["breaches"]:
                for b in r["breaches"]:
                    f.write(f"  ⚠ {b['Name']} ({str(b['BreachDate'])[:4]}) — {', '.join(b.get('DataClasses',[])[:3])}\n")
            else:
                f.write("  No breaches found (or API key not set)\n")
            f.write("\n")

        # Phone results
        if "phone" in all_results:
            r = all_results["phone"]
            f.write(f"[PHONE LOOKUP] — {r['phone']}\n")
            f.write("-" * 40 + "\n")
            for obs in r.get("intel", []):
                f.write(f"  → {obs}\n")
            f.write("\n")

        # EXIF results
        if "exif" in all_results:
            r = all_results["exif"]
            f.write(f"[EXIF METADATA] — {r['source']}\n")
            f.write("-" * 40 + "\n")
            for obs in r.get("intel", []):
                f.write(f"  → {obs}\n")
            if r.get("gps"):
                f.write(f"  ⚠ GPS FOUND: {r['gps'].get('maps_url')}\n")
            f.write("\n")

        f.write("=" * 60 + "\n")
        f.write("Generated by ShadowTrace\n")

    return output_path


def main():
    console.print(BANNER)
    args = parse_args()

    if not any([args.username, args.email, args.phone, args.image]):
        console.print("[bold red]Error:[/bold red] Provide at least one flag.\n")
        console.print("Examples:")
        console.print("  [cyan]python shadowtrace.py -u johndoe[/cyan]")
        console.print("  [cyan]python shadowtrace.py -u johndoe -e john@gmail.com[/cyan]")
        console.print("  [cyan]python shadowtrace.py -e john@gmail.com --hibp-key YOUR_KEY[/cyan]")
        console.print("  [cyan]python shadowtrace.py -p +12025551234[/cyan]")
        console.print("  [cyan]python shadowtrace.py -i photo.jpg[/cyan]")
        console.print("  [cyan]python shadowtrace.py -u johndoe -e john@gmail.com -p +1234567890 -i photo.jpg[/cyan]\n")
        return

    all_results = {}

    # ── Username scan ──
    if args.username:
        username_results = check_username(args.username)
        all_results["username"] = username_results

        found_count = len(username_results["found"])
        not_found_count = len(username_results["not_found"])
        blocked_count = len(username_results.get("blocked", []))
        console.print(Panel(
            f"[green]Found on {found_count} platform(s)[/green] out of {found_count + not_found_count} checked.\n"
            f"[dim]{blocked_count} site(s) blocked the scan.[/dim]",
            title="[bold]Username Scan Summary[/bold]",
            border_style="cyan"
        ))

    # ── GitHub scrape ──
    if args.username and not args.no_github:
        github_results = scrape_github(args.username)
        all_results["github"] = github_results

    # ── Reddit scrape ──
    if args.username and not args.no_reddit:
        reddit_results = scrape_reddit(args.username)
        all_results["reddit"] = reddit_results

    # ── Email breach check ──
    if args.email:
        email_results = check_email(args.email, api_key=args.hibp_key)
        all_results["email"] = email_results

    # ── Phone lookup ──
    if args.phone:
        phone_results = lookup_phone(args.phone)
        all_results["phone"] = phone_results

    # ── EXIF extraction ──
    if args.image:
        exif_results = extract_exif(args.image)
        all_results["exif"] = exif_results

    # ── Save report ──
    report_path = save_report(args, all_results, args.output)
    console.print(f"\n[bold green][+] Full report saved to:[/bold green] [yellow]{report_path}[/yellow]\n")


if __name__ == "__main__":
    main()
