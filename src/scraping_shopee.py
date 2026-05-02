"""
scraping_shopee.py
==================
Script untuk scraping review aplikasi Shopee dari Google Play Store
menggunakan library google-play-scraper.

Cara penggunaan:
    pip install google-play-scraper pandas
    python scraping_shopee.py

Output:
    shopee_reviews_raw.csv  – Dataset mentah hasil scraping
"""

import pandas as pd
import time
import random
from datetime import datetime
from google_play_scraper import reviews, Sort, app

# Konfigurasi
APP_ID       = "com.shopee.id"   # Package ID Shopee Indonesia
TARGET_COUNT = 15_000            # Target jumlah review
BATCH_SIZE   = 200               # Review per request (max 200)
OUTPUT_FILE  = "shopee_reviews_raw.csv"
LANG         = "id"              # Bahasa Indonesia
COUNTRY      = "id"              # Indonesia


def scrape_reviews(app_id: str, target: int, batch: int) -> pd.DataFrame:
    """Scrape review dari Google Play Store."""
    all_reviews = []
    continuation_token = None
    attempt = 0

    print(f"[{datetime.now():%H:%M:%S}] Mulai scraping {target:,} review …")

    while len(all_reviews) < target:
        try:
            result, continuation_token = reviews(
                app_id,
                lang=LANG,
                country=COUNTRY,
                sort=Sort.NEWEST,
                count=batch,
                continuation_token=continuation_token,
            )

            if not result:
                print("Tidak ada data lagi dari server.")
                break

            all_reviews.extend(result)
            attempt += 1
            collected = len(all_reviews)
            print(f"  [{attempt:>3}] Terkumpul: {collected:>6,} review")

            # Berhenti jika token habis
            if continuation_token is None:
                print("Continuation token habis – selesai.")
                break

            # Jeda acak agar tidak di-rate-limit
            time.sleep(random.uniform(0.5, 1.5))

        except Exception as exc:
            print(f"  Error: {exc} – menunggu 10 detik …")
            time.sleep(10)

    print(f"\nTotal review terkumpul: {len(all_reviews):,}")

    # Konversi ke DataFrame
    records = []
    for r in all_reviews:
        records.append({
            "review_id"    : r.get("reviewId", ""),
            "username"     : r.get("userName", ""),
            "rating"       : r.get("score", None),
            "review_text"  : r.get("content", ""),
            "thumbs_up"    : r.get("thumbsUpCount", 0),
            "reply_content": r.get("replyContent", ""),
            "at"           : r.get("at", None),
            "app_version"  : r.get("appVersion", ""),
        })

    df = pd.DataFrame(records)
    return df


def add_label_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Tambahkan kolom 'sentiment' berdasarkan rating bintang:
        rating 1-2  → negatif
        rating 3    → netral
        rating 4-5  → positif
    """
    def map_sentiment(rating):
        if rating in (1, 2):
            return "negatif"
        elif rating == 3:
            return "netral"
        else:
            return "positif"

    df["sentiment"] = df["rating"].apply(map_sentiment)
    return df


def main():
    # 1. Scraping
    df = scrape_reviews(APP_ID, TARGET_COUNT, BATCH_SIZE)

    # 2. Hapus duplikat
    before = len(df)
    df.drop_duplicates(subset=["review_id"], inplace=True)
    print(f"Hapus duplikat: {before - len(df):,} baris dihapus")

    # 3. Hapus baris dengan teks kosong
    df = df[df["review_text"].str.strip().ne("")]
    print(f"Setelah filter teks kosong: {len(df):,} review")

    # 4. Tambahkan label
    df = add_label_column(df)

    # 5. Simpan
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print(f"\n Dataset disimpan ke: {OUTPUT_FILE}")
    print(f"Distribusi sentimen:\n{df['sentiment'].value_counts()}")


if __name__ == "__main__":
    main()
