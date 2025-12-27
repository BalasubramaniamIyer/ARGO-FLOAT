# download_argo_all_fixed.py
import os
import re
import io
import json
import requests
import pandas as pd
from typing import Optional, Dict, List
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin
from bs4 import BeautifulSoup

GDAC_BASE = "https://data-argo.ifremer.fr"
INDEX_URL = f"{GDAC_BASE}/ar_index_global_prof.txt"
ERDDAP_BASE = "https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv"
STATE_PATH = "state_lastmod.json"

KNOWN_DACS = [
    "coriolis", "aoml", "csiro", "incois", "jma", "kma", "meds",
    "kordi", "bodc", "csio", "nmdis"
]

# Common BGC and core Argo file patterns
FILE_PATTERNS = [
    # Core Argo files
    "{wmo}_prof.nc", "{wmo}_meta.nc", "{wmo}_tech.nc",
    # BGC Argo files
    "{wmo}_Sprof.nc", "{wmo}_BRtraj.nc", "{wmo}_MRtraj.nc", "{wmo}_prof_BGC.nc",
    "{wmo}_Bprof.nc", "B{wmo}_prof.nc", "B{wmo}_Sprof.nc",
    # Trajectory files
    "{wmo}_Rtraj.nc", "{wmo}_traj.nc",
    # Auxiliary files
    "{wmo}_aux.nc", "{wmo}_Mprof.nc"
]

def load_state(path: str = STATE_PATH) -> Dict[str, Dict]:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_state(state: Dict[str, Dict], path: str = STATE_PATH) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
    os.replace(tmp, path)

def fetch_index_text(timeout: int = 60) -> Optional[str]:
    try:
        r = requests.get(INDEX_URL, timeout=timeout)
        if r.status_code == 200 and r.text:
            return r.text
        print(f"[WARN] Could not fetch index (HTTP {r.status_code})")
    except Exception as e:
        print(f"[WARN] Index fetch error: {e}")
    return None

def build_wmo_to_dac(index_text: str) -> Dict[str, str]:
    mapping = {}
    for m in re.finditer(r"dac/([^/\s]+)/(\d{7})", index_text):
        dac, wmo = m.group(1), m.group(2)
        mapping[wmo] = dac
    return mapping

def resolve_dac_from_erddap(wmo: str, timeout: int = 30) -> Optional[str]:
    url = f"{ERDDAP_BASE}?data_centre&platform_number=%22{wmo}%22"
    try:
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200 and r.text.strip():
            lines = r.text.strip().split('\n')
            if len(lines) > 1:
                data_line = lines[1] if len(lines) == 2 else lines[2]
                df = pd.read_csv(io.StringIO('\n'.join([lines[0], data_line])))
                if "data_centre" in df.columns and len(df) > 0:
                    dc = str(df["data_centre"].iloc[0]).strip().lower()
                    if dc in KNOWN_DACS:
                        return dc
                    alias = {
                        "coriolis": "coriolis", "aoml": "aoml", "csiro": "csiro",
                        "incois": "incois", "jma": "jma", "kma": "kma", "meds": "meds",
                        "kordi": "kordi", "bodc": "bodc", "csio": "csio", "nmdis": "nmdis"
                    }
                    return alias.get(dc)
    except Exception as e:
        print(f"[INFO] ERDDAP data_centre lookup failed for {wmo}: {e}")
    return None

def url_exists(url: str, timeout: int = 15) -> bool:
    try:
        r = requests.head(url, timeout=timeout)
        if r.status_code == 200:
            return True
        # If HEAD fails, try GET
        r = requests.get(url, stream=True, timeout=timeout)
        return r.status_code == 200
    except Exception:
        return False

def resolve_dac(wmo: str, index_map: Dict[str, str]) -> Optional[str]:
    if wmo in index_map:
        return index_map[wmo]
    dc = resolve_dac_from_erddap(wmo)
    if dc:
        return dc
    for dac in KNOWN_DACS:
        test_url = f"{GDAC_BASE}/dac/{dac}/{wmo}/{wmo}_prof.nc"
        if url_exists(test_url):
            return dac
    return None

def get_remote_headers(url: str, timeout: int = 30) -> Dict[str, str]:
    try:
        h = requests.head(url, timeout=timeout)
        if h.status_code == 200:
            return h.headers
    except Exception:
        pass
    try:
        g = requests.get(url, stream=True, timeout=timeout)
        if g.status_code == 200:
            return g.headers
    except Exception:
        pass
    return {}

def list_files_in_directory(dac: str, wmo: str, timeout: int = 30) -> List[str]:
    """List all files available in the float's directory"""
    directory_url = f"{GDAC_BASE}/dac/{dac}/{wmo}/"
    files = []
    
    try:
        print(f"[INFO] Scanning directory: {directory_url}")
        response = requests.get(directory_url, timeout=timeout)
        
        if response.status_code == 200:
            # Parse HTML directory listing
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all links that end with .nc (NetCDF files)
            for link in soup.find_all('a'):
                href = link.get('href')
                if href and href.endswith('.nc'):
                    files.append(href)
            
            print(f"[INFO] Found {len(files)} NetCDF files in directory")
        else:
            print(f"[WARN] Could not access directory listing (HTTP {response.status_code})")
            
    except Exception as e:
        print(f"[ERROR] Failed to list directory: {e}")
    
    return files

def conditional_download(url: str, dest: str, state: Dict[str, Dict], key: str, timeout: int = 120) -> bool:
    headers = {}
    prev_lm = None
    if key in state:
        prev_lm = state[key].get("last_modified")
        if prev_lm:
            headers["If-Modified-Since"] = prev_lm
        if (et := state[key].get("etag")):
            headers["If-None-Match"] = et

    try:
        r = requests.get(url, headers=headers, timeout=timeout, stream=True)
        if r.status_code == 304:
            lm_to_show = prev_lm if prev_lm else "Unknown"
            print(f"[SKIP] Up-to-date: {os.path.basename(dest)} | Last-Modified: {lm_to_show}")
            return False

        if r.status_code != 200:
            print(f"[MISS] {os.path.basename(dest)} (HTTP {r.status_code})")
            return False

        os.makedirs(os.path.dirname(dest), exist_ok=True)
        
        # Download with progress tracking for large files
        total_size = int(r.headers.get('content-length', 0))
        downloaded_size = 0
        
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded_size += len(chunk)
                    if total_size > 0:
                        percent = (downloaded_size / total_size) * 100
                        print(f"\r[DOWNLOAD] {os.path.basename(dest)}: {percent:.1f}%", end="")
        
        print()  # New line after progress

        last_mod = r.headers.get("Last-Modified")
        etag = r.headers.get("ETag")
        clen = r.headers.get("Content-Length")
        state[key] = {"last_modified": last_mod, "etag": etag, "content_length": clen}

        if last_mod:
            try:
                dt = parsedate_to_datetime(last_mod)
                ts = dt.timestamp()
                os.utime(dest, (ts, ts))
            except Exception:
                pass

        file_size_mb = downloaded_size / (1024 * 1024)
        print(f"[OK] Downloaded: {os.path.basename(dest)} ({file_size_mb:.1f} MB)")
        return True

    except Exception as e:
        print(f"[ERR] {os.path.basename(dest)} -> {e}")
        return False

def download_float_files(dac: str, wmo: str, out_base: str, state: Dict[str, Dict]) -> int:
    """Download all available files for a float"""
    downloaded_count = 0
    
    # Method 1: Try to list directory and download all .nc files
    files = list_files_in_directory(dac, wmo)
    
    if files:
        # Download all files found in directory listing
        for filename in files:
            url = f"{GDAC_BASE}/dac/{dac}/{wmo}/{filename}"
            dest = os.path.join(out_base, wmo, filename)
            key = f"{wmo}/{filename}"
            
            if conditional_download(url, dest, state, key):
                downloaded_count += 1
    else:
        # Method 2: Fallback to predefined patterns if directory listing fails
        print(f"[INFO] Directory listing failed, trying predefined file patterns")
        
        for pattern in FILE_PATTERNS:
            filename = pattern.format(wmo=wmo)
            url = f"{GDAC_BASE}/dac/{dac}/{wmo}/{filename}"
            dest = os.path.join(out_base, wmo, filename)
            key = f"{wmo}/{filename}"
            
            # Check if file exists before downloading
            if url_exists(url):
                if conditional_download(url, dest, state, key):
                    downloaded_count += 1
            else:
                print(f"[INFO] File not available: {filename}")
    
    return downloaded_count

def main():
    # BGC floats in Indian Ocean and other regions
    float_ids = [
        '1901514', '1901740', '1901743', '1902457', '1902458', 
        '5906537', '5906538', '5906539', '5906540', '5906969', 
        '7902130', '2903915', '2903885'  # Added the BGC floats mentioned
    ]
    
    out_base = "argo_downloads"
    
    # Create output directory
    os.makedirs(out_base, exist_ok=True)
    
    state = load_state()
    print(f"[INFO] Loaded download state for {len(state)} files")

    # Build WMO->DAC map
    index_text = fetch_index_text()
    index_map = build_wmo_to_dac(index_text) if index_text else {}
    print(f"[INFO] Built mapping for {len(index_map)} WMOs")

    total_downloaded = 0
    successful_floats = []
    failed_floats = []

    for wmo in float_ids:
        print(f"\n{'='*60}")
        print(f"Processing Float: {wmo}")
        print(f"{'='*60}")
        
        dac = resolve_dac(wmo, index_map)
        if not dac:
            print(f"[SKIP] Could not resolve DAC for {wmo}")
            failed_floats.append(wmo)
            continue

        print(f"[INFO] Using DAC: {dac}")
        
        # Create float-specific directory
        float_dir = os.path.join(out_base, wmo)
        os.makedirs(float_dir, exist_ok=True)
        
        # Download all available files for this float
        downloaded = download_float_files(dac, wmo, out_base, state)
        
        if downloaded > 0:
            total_downloaded += downloaded
            successful_floats.append(wmo)
            print(f"[SUCCESS] Downloaded {downloaded} files for float {wmo}")
        else:
            failed_floats.append(wmo)
            print(f"[WARNING] No files downloaded for float {wmo}")

    # Save state and generate summary
    save_state(state)
    
    print(f"\n{'='*60}")
    print("DOWNLOAD SUMMARY")
    print(f"{'='*60}")
    print(f"Total floats processed: {len(float_ids)}")
    print(f"Successful downloads: {len(successful_floats)} floats")
    print(f"Failed downloads: {len(failed_floats)} floats")
    print(f"Total files downloaded: {total_downloaded}")
    
    if successful_floats:
        print(f"\nSuccessful floats: {', '.join(successful_floats)}")
    
    if failed_floats:
        print(f"Failed floats: {', '.join(failed_floats)}")
    
    print(f"\nFiles saved to: {os.path.abspath(out_base)}")
    print("Done.")

if __name__ == "__main__":
    main()