import os
import sys
import json
import argparse
import time
from datetime import datetime
import urllib.parse
import re
import logging

# Reconfigure terminal stdout/stderr to support Unicode/Emojis on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from scraper import scrape_website, clean_url
from llm import generate_campaign_data
from image_generator import generate_image

def slugify(value):
    """Convert a string to a safe directory name."""
    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    return re.sub(r"[-\s]+", "_", value)

def save_text(filepath, content):
    """Helper to save text content to a file."""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

def run_pipeline(url, output_root="output", platform="Instagram", preferred_tone="Auto-Detect"):
    """
    Run the entire marketing automation pipeline end-to-end.
    Returns the campaign directory path and campaign details dictionary.
    """
    start_time = time.time()
    
    # 1. Pre-parse domain to create the directory and log file first
    try:
        cleaned_url = clean_url(url)
        parsed_url = urllib.parse.urlparse(cleaned_url)
        domain = parsed_url.netloc.replace("www.", "")
        if not domain:
            domain = "unknown_domain"
    except Exception:
        domain = "invalid_domain"
        
    domain_slug = slugify(domain)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    campaign_dir = os.path.join(output_root, f"campaign_{domain_slug}_{timestamp}")
    os.makedirs(campaign_dir, exist_ok=True)
    
    # Configure logging for this specific campaign execution
    log_file = os.path.join(campaign_dir, "pipeline.log")
    logger = logging.getLogger(f"pipeline_{timestamp}")
    logger.setLevel(logging.INFO)
    
    # File handler
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s", "%Y-%m-%d %H:%M:%S"))
    logger.addHandler(fh)
    
    # Console stream handler
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.addHandler(sh)
    
    logger.info("=" * 60)
    logger.info(f"STARTING AUTO-MARKETER PIPELINE (Platform: {platform}, Tone: {preferred_tone})")
    logger.info(f"Target URL: {url}")
    logger.info("=" * 60)
    
    try:
        # --- Step 1: Scraping ---
        logger.info("[1/3] Scraping Website Content...")
        scrape_start = time.time()
        scraped_data = scrape_website(url)
        scrape_duration = time.time() - scrape_start
        
        if not scraped_data:
            logger.error("Scraping failed completely.")
            return None, None
            
        logger.info(f"Scraping completed in {scrape_duration:.2f}s ({scraped_data['source']})")
        logger.info(f"    Title: {scraped_data['title']}")
        logger.info(f"    Domain: {scraped_data['domain']}")
        logger.info(f"    Content Length: {len(scraped_data['content'])} characters")
        
        # --- Step 2: LLM Campaign Synthesis & Prompt Translation ---
        logger.info("[2/3] Chaining LLM for Caption Synthesis & Image Prompt Translation...")
        llm_start = time.time()
        campaign_data = generate_campaign_data(scraped_data, platform, preferred_tone)
        llm_duration = time.time() - llm_start
        
        logger.info(f"LLM processing completed in {llm_duration:.2f}s")
        logger.info(f"    Detected Tone: {campaign_data['tone']}")
        logger.info(f"    Marketing Caption: {campaign_data['caption']}")
        logger.info(f"    Image Prompt: {campaign_data['image_prompt'][:120]}...")
        
        # File paths
        caption_path = os.path.join(campaign_dir, "caption.txt")
        prompt_path = os.path.join(campaign_dir, "image_prompt.txt")
        scraped_path = os.path.join(campaign_dir, "scraped_content.txt")
        image_path = os.path.join(campaign_dir, "marketing_image.png")
        metadata_path = os.path.join(campaign_dir, "metadata.json")
        
        # Save text outputs
        save_text(caption_path, campaign_data["caption"])
        save_text(prompt_path, campaign_data["image_prompt"])
        save_text(scraped_path, scraped_data["content"])
        
        # --- Step 3: Image Generation ---
        logger.info("[3/3] Generating Visual Assets...")
        image_start = time.time()
        
        # Pass prompt, caption, title, and tone for Pillow design fallback matching
        generated_image = generate_image(
            prompt=campaign_data["image_prompt"],
            caption=campaign_data["caption"],
            title=scraped_data["title"],
            tone=campaign_data["tone"],
            output_path=image_path
        )
        
        image_duration = time.time() - image_start
        total_duration = time.time() - start_time
        
        if generated_image:
            logger.info(f"Image assets generated in {image_duration:.2f}s")
            status = "Success"
        else:
            logger.warning("Image generation failed.")
            status = "Success_With_Failed_Image"
            
        # Compile and save metadata
        metadata = {
            "url": url,
            "domain": scraped_data["domain"],
            "title": scraped_data["title"],
            "scrape_source": scraped_data["source"],
            "tone": campaign_data["tone"],
            "caption": campaign_data["caption"],
            "image_prompt": campaign_data["image_prompt"],
            "platform": platform,
            "timestamp": datetime.now().isoformat(),
            "status": status,
            "metrics": {
                "scrape_time_seconds": scrape_duration,
                "llm_time_seconds": llm_duration,
                "image_time_seconds": image_duration,
                "total_time_seconds": total_duration
            },
            "files": {
                "caption": "caption.txt",
                "image_prompt": "image_prompt.txt",
                "scraped_content": "scraped_content.txt",
                "image": "marketing_image.png" if generated_image else None,
                "log": "pipeline.log"
            }
        }
        
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)
            
        # --- Create / Update "Latest" Soft-cache for easy referencing ---
        latest_dir = os.path.join(output_root, "latest")
        os.makedirs(latest_dir, exist_ok=True)
        
        save_text(os.path.join(latest_dir, "caption.txt"), campaign_data["caption"])
        save_text(os.path.join(latest_dir, "image_prompt.txt"), campaign_data["image_prompt"])
        with open(os.path.join(latest_dir, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)
        if generated_image and os.path.exists(image_path):
            import shutil
            shutil.copy2(image_path, os.path.join(latest_dir, "marketing_image.png"))
            
        logger.info("=" * 60)
        logger.info("PIPELINE RUN COMPLETED")
        logger.info("=" * 60)
        logger.info(f"    Campaign Output Folder: {campaign_dir}")
        logger.info(f"    Paired Assets:")
        logger.info(f"       - Caption: {caption_path}")
        logger.info(f"       - Image: {image_path if generated_image else 'None (Failed)'}")
        logger.info(f"       - Log: {log_file}")
        logger.info(f"    Saved 'Latest' Shortcut in: {latest_dir}/")
        logger.info("=" * 60 + "\n")
        
        return campaign_dir, metadata
        
    except Exception as e:
        logger.exception(f"Fatal exception during pipeline run: {e}")
        return None, None
    finally:
        # Close file handles to release the lock on pipeline.log
        fh.close()
        logger.removeHandler(fh)
        logger.removeHandler(sh)

def main():
    parser = argparse.ArgumentParser(description="Auto-Marketer AI Orchestration Pipeline - Submitted by Shreya singh")
    parser.add_argument(
        "--url", "-u", 
        type=str, 
        help="The website URL to generate the campaign from"
    )
    parser.add_argument(
        "--out", "-o", 
        type=str, 
        default="output", 
        help="Root directory to save generated campaigns (default: output)"
    )
    parser.add_argument(
        "--platform", "-p",
        type=str,
        default="Instagram",
        choices=["Instagram", "LinkedIn", "X (Twitter)", "Facebook"],
        help="The target marketing platform (default: Instagram)"
    )
    parser.add_argument(
        "--tone", "-t",
        type=str,
        default="Auto-Detect",
        choices=["Auto-Detect", "Professional", "Quirky & Fun", "Minimalist & Luxurious", "Bold & Energetic"],
        help="The preferred brand copywriting tone (default: Auto-Detect)"
    )
    args = parser.parse_args()
    
    url = args.url
    if not url:
        url = input("Enter Website URL: ").strip()
        
    if not url:
        print("[-] Error: URL cannot be empty.")
        sys.exit(1)
        
    platform = args.platform
    tone = args.tone
    
    # Fallback to CLI interactive select mode if URL was input interactively
    if not args.url:
        print("\nSelect Target Platform:")
        print("1. Instagram")
        print("2. LinkedIn")
        print("3. X (Twitter)")
        print("4. Facebook")
        p_choice = input("Enter choice (1-4, default 1): ").strip()
        if p_choice == "2":
            platform = "LinkedIn"
        elif p_choice == "3":
            platform = "X (Twitter)"
        elif p_choice == "4":
            platform = "Facebook"
            
        print("\nSelect Preferred Tone:")
        print("1. Auto-Detect")
        print("2. Professional")
        print("3. Quirky & Fun")
        print("4. Minimalist & Luxurious")
        print("5. Bold & Energetic")
        t_choice = input("Enter choice (1-5, default 1): ").strip()
        if t_choice == "2":
            tone = "Professional"
        elif t_choice == "3":
            tone = "Quirky & Fun"
        elif t_choice == "4":
            tone = "Minimalist & Luxurious"
        elif t_choice == "5":
            tone = "Bold & Energetic"

    campaign_dir, metadata = run_pipeline(url, args.out, platform, tone)
    if not campaign_dir:
        sys.exit(1)

if __name__ == "__main__":
    main()