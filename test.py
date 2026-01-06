import time
from pathlib import Path

import requests


def dir_packages(path):
    return [str(f) for f in Path(path).rglob("*") if f.is_file()]


def get_scan_results(analysis_id, headers):
    """Retrieve the actual scan results using the analysis ID"""
    url = f"https://www.virustotal.com/api/v3/analyses/{analysis_id}"

    # Poll for results (scanning takes time)
    max_attempts = 20
    for attempt in range(max_attempts):
        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            data = response.json()
            status = data['data']['attributes']['status']

            if status == 'completed':
                return data
            else:
                print(f"  Status: {status}... waiting")
                time.sleep(1)
        else:
            print(f"  Error retrieving results: {response.status_code}")
            return None

    print("  Timeout waiting for results")
    return None

def display_results(results, filename):
    """Display scan results in a readable format"""
    if not results:
        return

    attrs = results['data']['attributes']
    stats = attrs['stats']

    print(f"\n{'=' * 60}")
    print(f"File: {filename}")
    print(f"{'=' * 60}")
    print(f"Malicious: {stats.get('malicious', 0)}")
    print(f"Suspicious: {stats.get('suspicious', 0)}")
    print(f"Undetected: {stats.get('undetected', 0)}")
    print(f"Harmless: {stats.get('harmless', 0)}")

    # Show which engines detected threats
    if stats.get('malicious', 0) > 0 or stats.get('suspicious', 0) > 0:
        print("\nDetections:")
        for engine, result in attrs.get('results', {}).items():
            if result['category'] in ['malicious', 'suspicious']:
                print(f"  {engine}: {result['result']} ({result['category']})")

    print(f"{'=' * 60}\n")


def scan_file(files):
    url = "https://www.virustotal.com/api/v3/files"
    headers = {
        "x-apikey": "003d1104f7c6843f74e00dba113b64c6d25cabba608dd2e01bec7283ddae34d9"
    }

    for f in files:
        print(f"\nScanning: {f}")
        try:
            # Submit file for scanning
            with open(f, "rb") as file:
                response = requests.post(
                    url,
                    headers=headers,
                    files={"file": file}
                )

            if response.status_code == 200:
                result = response.json()
                analysis_id = result['data']['id']
                print(f"  Submitted successfully. Analysis ID: {analysis_id}")

                # Get the actual scan results
                scan_results = get_scan_results(analysis_id, headers)
                display_results(scan_results, f)

            else:
                print(f"  Error {response.status_code}: {response.text}")

            # Rate limiting for free tier (4 requests/minute)
            time.sleep(1)

        except FileNotFoundError:
            print(f"  File not found: {f}")
        except Exception as e:
            print(f"  Error processing file: {e}")


def main():
    path = input("Enter the path: ")
    try:
        files_list = dir_packages(path)
        print(f"\nFound {len(files_list)} files to scan")

        if len(files_list) == 0:
            print("No files found in the specified path")
            return

        confirm = input(f"Proceed with scanning {len(files_list)} files? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Scan cancelled")
            return

        scan_file(files_list)
        print("\nScan complete!")

    except Exception as e:
        print("Error:", e)


if __name__ == "__main__":
    main()