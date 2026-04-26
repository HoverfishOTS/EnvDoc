import os
import time
import requests
import json

def fetch_github_issues(query, token):
    url = f"https://api.github.com/search/issues?q={requests.utils.quote(query)}&per_page=5"
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json().get("items", [])
        else:
            print(f"GitHub Error: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        print(f"GitHub Request Error: {e}")
        return []

def fetch_stackoverflow_issues():
    url = "https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&q=python%20cuda%20ubuntu%20cannot%20open%20shared%20object%20file&accepted=True&site=stackoverflow&filter=withbody"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.json().get("items", [])
        else:
            print(f"SO Error: {response.status_code}")
            return []
    except Exception as e:
        print(f"SO Request Error: {e}")
        return []

def fetch_discourse_issues():
    url = "https://discuss.pytorch.org/search.json?q=cuda%20libcusparse%20installation%20error"
    time.sleep(2)
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.json().get("topics", [])
        return []
    except Exception as e:
        return []

def main():
    github_api_key = None
    if os.path.exists(".env"):
        with open(".env", "r") as f:
            for line in f:
                if "GITHUB_API_KEY" in line:
                    github_api_key = line.split("=", 1)[1].strip()

    results = {}
    
    print("Fetching from GitHub API...")
    queries = [
        "is:issue repo:pytorch/pytorch libc10.so cannot open shared object file",
        "is:issue repo:TimDettmers/bitsandbytes make sure you have c++ compiler",
        "is:issue repo:huggingface/transformers libcusparse cannot open shared object file"
    ]
    github_results = []
    for q in queries:
        github_results.extend(fetch_github_issues(q, github_api_key))
    
    results["github"] = [{"title": item.get("title"), "body_snippet": str(item.get("body", ""))[:500]} for item in github_results if item.get("body")]
    
    print("Fetching from Stack Exchange API...")
    so_results = fetch_stackoverflow_issues()
    results["stackoverflow"] = [{"title": item.get("title"), "body_snippet": str(item.get("body", ""))[:500]} for item in so_results]
    
    print("Fetching from PyTorch Discourse API...")
    discourse_results = fetch_discourse_issues()
    results["discourse"] = [{"title": item.get("title")} for item in discourse_results[:5]]
    
    with open("raw_scraped_data.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4)
        
    print(f"Scraping complete. Found {len(results['github'])} GH issues, {len(results['stackoverflow'])} SO issues, {len(results['discourse'])} Discourse topics.")

if __name__ == "__main__":
    main()
