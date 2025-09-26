import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
import argparse

# AWS link patterns
AWS_PATTERNS = {
    "S3": re.compile(
        r'https?://([a-z0-9\-\.]+)\.s3(?:[\.-][a-z0-9\-]+)?\.amazonaws\.com(?:/[^\s]*)?',
        re.IGNORECASE
    ),
    "CloudFront": re.compile(
        r'https?://[^ ]*\.cloudfront\.net/[^\s]*',
        re.IGNORECASE
    ),
    "API Gateway": re.compile(
        r'https?://[^ ]*\.execute-api\.[^/]+\.amazonaws\.com/[^\s]*',
        re.IGNORECASE
    ),
}

def is_same_domain(base_url, test_url):
    try:
        return urlparse(base_url).netloc == urlparse(test_url).netloc
    except:
        return False

def extract_links_from_html(html, base_url):
    soup = BeautifulSoup(html, 'html.parser')
    links = set()
    for tag in soup.find_all(['a', 'link', 'script', 'img', 'iframe', 'source']):
        href = tag.get('href') or tag.get('src')
        if href:
            full_url = urljoin(base_url, href)
            links.add(full_url)
    return links

def crawl_recursive(start_url, max_depth):
    visited = set()
    all_links = set()

    def crawl(url, depth):
        if depth > max_depth or url in visited:
            return
        visited.add(url)

        print(f"[+] Crawling ({depth}): {url}")
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
        except Exception as e:
            print(f"[-] Failed to fetch {url}: {e}")
            return

        links = extract_links_from_html(resp.text, url)
        for link in links:
            all_links.add(link)
            if is_same_domain(start_url, link):
                crawl(link, depth + 1)

    crawl(start_url, 0)
    return all_links

def categorize_links(links):
    aws_links = {key: [] for key in AWS_PATTERNS}
    non_aws_links = []

    for link in links:
        matched = False
        for category, pattern in AWS_PATTERNS.items():
            if pattern.search(link):
                aws_links[category].append(link)
                matched = True
                break
        if not matched:
            non_aws_links.append(link)

    return aws_links, non_aws_links


def main():
    parser = argparse.ArgumentParser(description="Extract and categorize AWS-related links from a website.")
    parser.add_argument("url", help="Target URL to crawl (e.g., https://example.com)")
    parser.add_argument("--depth", type=int, default=0, help="Crawl depth (default: 0 = single page)")

    args = parser.parse_args()
    target_url = args.url
    crawl_depth = args.depth

    print(f"\n🌐 Starting crawl at: {target_url}")
    print(f"↪️  Max depth: {crawl_depth}\n")

    all_links = crawl_recursive(target_url, crawl_depth)
    aws_links, non_aws_links = categorize_links(all_links)

    print("\n🎯 AWS-related links found:")
    for category, links in aws_links.items():
        print(f"\n[{category}]")
        if links:
            for link in links:
                print(f"  - {link}")
        else:
            print("  (none found)")

    print("\n🌐 Non-AWS links found:")
    if non_aws_links:
        for link in non_aws_links:
            print(f"  - {link}")
    else:
        print("  (none found)")

    print(f"\n[✓] Total links extracted: {len(all_links)}")
    print(f"[✓] AWS-related links: {sum(len(v) for v in aws_links.values())}")
    print(f"[✓] Non-AWS links: {len(non_aws_links)}")


if __name__ == "__main__":
    main()
