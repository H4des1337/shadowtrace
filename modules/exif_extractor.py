import os
import struct
import requests
from rich.console import Console

console = Console()

# EXIF tag IDs we care about
EXIF_TAGS = {
    0x010F: "Camera Make",
    0x0110: "Camera Model",
    0x0132: "Date/Time Modified",
    0x9003: "Date/Time Original",
    0x9004: "Date/Time Digitized",
    0x8827: "ISO Speed",
    0x920A: "Focal Length",
    0xA434: "Lens Model",
    0x013B: "Artist",
    0x8298: "Copyright",
    0x0131: "Software",
}

def _read_exif_from_bytes(data: bytes) -> dict:
    """Parse EXIF from raw JPEG bytes without any external library."""
    tags = {}

    # JPEG must start with FFD8
    if data[:2] != b'\xff\xd8':
        return tags

    i = 2
    while i < len(data) - 1:
        if data[i] != 0xff:
            break
        marker = data[i+1]
        i += 2

        if marker == 0xe1:  # APP1 — EXIF lives here
            length = struct.unpack(">H", data[i:i+2])[0]
            segment = data[i+2:i+length]
            i += length

            if segment[:6] != b'Exif\x00\x00':
                continue

            tiff = segment[6:]
            byte_order = tiff[:2]
            big_endian = (byte_order == b'MM')
            endian = ">" if big_endian else "<"

            ifd_offset = struct.unpack(endian + "I", tiff[4:8])[0]
            num_entries = struct.unpack(endian + "H", tiff[ifd_offset:ifd_offset+2])[0]

            for e in range(num_entries):
                entry_offset = ifd_offset + 2 + e * 12
                if entry_offset + 12 > len(tiff):
                    break
                tag = struct.unpack(endian + "H", tiff[entry_offset:entry_offset+2])[0]
                type_ = struct.unpack(endian + "H", tiff[entry_offset+2:entry_offset+4])[0]
                count = struct.unpack(endian + "I", tiff[entry_offset+4:entry_offset+8])[0]
                value_raw = tiff[entry_offset+8:entry_offset+12]

                if tag in EXIF_TAGS:
                    try:
                        if type_ == 2:  # ASCII string
                            if count > 4:
                                str_offset = struct.unpack(endian + "I", value_raw)[0]
                                value = tiff[str_offset:str_offset+count].decode("ascii", errors="ignore").strip("\x00")
                            else:
                                value = value_raw[:count].decode("ascii", errors="ignore").strip("\x00")
                            if value:
                                tags[EXIF_TAGS[tag]] = value
                    except Exception:
                        pass
        elif marker in (0xd9, 0xda):
            break
        else:
            if i + 2 > len(data):
                break
            length = struct.unpack(">H", data[i:i+2])[0]
            i += length

    return tags


def _extract_gps(data: bytes) -> dict:
    """Extract GPS coordinates from JPEG EXIF."""
    gps = {}

    if data[:2] != b'\xff\xd8':
        return gps

    i = 2
    while i < len(data) - 1:
        if data[i] != 0xff:
            break
        marker = data[i+1]
        i += 2

        if marker == 0xe1:
            length = struct.unpack(">H", data[i:i+2])[0]
            segment = data[i+2:i+length]
            i += length

            if segment[:6] != b'Exif\x00\x00':
                continue

            tiff = segment[6:]
            byte_order = tiff[:2]
            endian = ">" if byte_order == b'MM' else "<"

            ifd_offset = struct.unpack(endian + "I", tiff[4:8])[0]
            num_entries = struct.unpack(endian + "H", tiff[ifd_offset:ifd_offset+2])[0]

            gps_offset = None
            for e in range(num_entries):
                entry_offset = ifd_offset + 2 + e * 12
                if entry_offset + 12 > len(tiff):
                    break
                tag = struct.unpack(endian + "H", tiff[entry_offset:entry_offset+2])[0]
                if tag == 0x8825:  # GPSInfo IFD pointer
                    gps_offset = struct.unpack(endian + "I", tiff[entry_offset+8:entry_offset+12])[0]
                    break

            if gps_offset is None:
                continue

            num_gps = struct.unpack(endian + "H", tiff[gps_offset:gps_offset+2])[0]
            gps_tags = {}

            for e in range(num_gps):
                entry_offset = gps_offset + 2 + e * 12
                if entry_offset + 12 > len(tiff):
                    break
                tag = struct.unpack(endian + "H", tiff[entry_offset:entry_offset+2])[0]
                type_ = struct.unpack(endian + "H", tiff[entry_offset+2:entry_offset+4])[0]
                count = struct.unpack(endian + "I", tiff[entry_offset+4:entry_offset+8])[0]
                value_raw = tiff[entry_offset+8:entry_offset+12]

                try:
                    if type_ == 2:  # ASCII
                        val_offset = struct.unpack(endian + "I", value_raw)[0] if count > 4 else None
                        if val_offset:
                            gps_tags[tag] = tiff[val_offset:val_offset+count].decode("ascii", errors="ignore").strip("\x00")
                        else:
                            gps_tags[tag] = value_raw[:count].decode("ascii", errors="ignore").strip("\x00")
                    elif type_ == 5:  # RATIONAL
                        val_offset = struct.unpack(endian + "I", value_raw)[0]
                        rationals = []
                        for r in range(count):
                            num = struct.unpack(endian + "I", tiff[val_offset + r*8:val_offset + r*8 + 4])[0]
                            den = struct.unpack(endian + "I", tiff[val_offset + r*8 + 4:val_offset + r*8 + 8])[0]
                            rationals.append(num / den if den != 0 else 0)
                        gps_tags[tag] = rationals
                except Exception:
                    pass

            # Convert DMS to decimal degrees
            # Tag 1=LatRef, 2=Lat, 3=LonRef, 4=Lon
            if 2 in gps_tags and 4 in gps_tags:
                lat_vals = gps_tags[2]
                lon_vals = gps_tags[4]
                if len(lat_vals) == 3 and len(lon_vals) == 3:
                    lat = lat_vals[0] + lat_vals[1]/60 + lat_vals[2]/3600
                    lon = lon_vals[0] + lon_vals[1]/60 + lon_vals[2]/3600
                    if gps_tags.get(1, "N") == "S":
                        lat = -lat
                    if gps_tags.get(3, "E") == "W":
                        lon = -lon
                    gps["latitude"] = round(lat, 6)
                    gps["longitude"] = round(lon, 6)
                    gps["maps_url"] = f"https://maps.google.com/?q={lat},{lon}"

        elif marker in (0xd9, 0xda):
            break
        else:
            if i + 2 > len(data):
                break
            length = struct.unpack(">H", data[i:i+2])[0]
            i += length

    return gps


def extract_exif(source: str) -> dict:
    """
    Extract EXIF metadata from a local file path or a URL.
    Works on JPEG images only (most phone photos are JPEG).
    """

    results = {
        "source": source,
        "tags": {},
        "gps": {},
        "intel": []
    }

    console.print(f"\n[bold cyan][+] EXIF Metadata Extraction:[/bold cyan] [yellow]{source}[/yellow]\n")

    # ── Load image data ──
    try:
        if source.startswith("http://") or source.startswith("https://"):
            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(source, headers=headers, timeout=10)
            if response.status_code != 200:
                console.print(f"    [red]✗ Could not fetch image (status {response.status_code})[/red]")
                return results
            image_data = response.content
            console.print(f"    [green]✓ Image fetched[/green] ({len(image_data)//1024} KB)")
        else:
            if not os.path.exists(source):
                console.print(f"    [red]✗ File not found: {source}[/red]")
                return results
            with open(source, "rb") as f:
                image_data = f.read()
            console.print(f"    [green]✓ File loaded[/green] ({len(image_data)//1024} KB)")

    except Exception as e:
        console.print(f"    [red]✗ Error loading image: {e}[/red]")
        return results

    # ── Extract EXIF tags ──
    tags = _read_exif_from_bytes(image_data)
    results["tags"] = tags

    if tags:
        console.print(f"\n    [bold]EXIF Tags Found:[/bold]")
        for key, value in tags.items():
            console.print(f"    [cyan]{key:<25}[/cyan]: [white]{value}[/white]")
            results["intel"].append(f"{key}: {value}")
    else:
        console.print("    [yellow]No EXIF tags found (image may be stripped or not JPEG)[/yellow]")

    # ── Extract GPS ──
    gps = _extract_gps(image_data)
    results["gps"] = gps

    if gps:
        console.print(f"\n    [bold red]⚠  GPS DATA FOUND — LOCATION EXPOSED[/bold red]")
        console.print(f"    Latitude    : [red]{gps.get('latitude')}[/red]")
        console.print(f"    Longitude   : [red]{gps.get('longitude')}[/red]")
        console.print(f"    Google Maps : [cyan]{gps.get('maps_url')}[/cyan]")
        results["intel"].append(f"GPS: {gps.get('latitude')}, {gps.get('longitude')}")
        results["intel"].append(f"Maps: {gps.get('maps_url')}")
    else:
        console.print("    [green]✓ No GPS data found in this image.[/green]")

    if results["intel"]:
        console.print(f"\n    [bold red][ OSINT OBSERVATIONS ][/bold red]")
        for obs in results["intel"]:
            console.print(f"    [red]→[/red] {obs}")

    return results
