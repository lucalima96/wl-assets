"""
WL Assets Deploy — automação completa
======================================
O que faz:
  1. Copia imagens (*.jpg) para o repo wl-assets → push GitHub → Cloudflare Pages
  2. Sobe vídeos (*.mp4) direto para o R2 via wrangler
  3. Gera o CSV do catálogo Meta com todas as URLs preenchidas

Uso:
  python3 deploy.py --folder "/caminho/para/pasta/com/criativos"

  Exemplo:
  python3 deploy.py --folder "/Users/lucaslima/Downloads/WL - GELATIN"
"""

import argparse
import csv
import os
import subprocess
import sys
from pathlib import Path

PAGES_URL = "https://wl-assets.pages.dev"
R2_BUCKET = "wl-assets-videos"
R2_URL = "https://pub-9d10bda092d2426fbd691c00f5947569.r2.dev"
REPO_DIR = Path(__file__).parent
IMAGES_DIR = REPO_DIR / "creatives"


def run(cmd, cwd=None):
    result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"ERRO: {cmd}\n{result.stderr}")
        sys.exit(1)
    return result.stdout.strip()


def upload_images(files):
    print("\n📸 Copiando imagens para o repo...")
    IMAGES_DIR.mkdir(exist_ok=True)

    for f in files:
        dest = IMAGES_DIR / f.name
        dest.write_bytes(f.read_bytes())
        print(f"  ✓ {f.name}")

    print("\n🚀 Push para GitHub (Cloudflare Pages deploy automático)...")
    run("git add creatives/", cwd=REPO_DIR)
    run('git commit -m "update creatives"', cwd=REPO_DIR)
    run("git push origin main", cwd=REPO_DIR)
    print("  ✓ Deploy iniciado no Cloudflare Pages")


def upload_videos(files):
    print("\n🎬 Subindo vídeos para R2...")
    for f in files:
        print(f"  Enviando {f.name} ({f.stat().st_size // 1024 // 1024}MB)...")
        run(f'wrangler r2 object put {R2_BUCKET}/{f.name} --file "{f}"')
        print(f"  ✓ {f.name}")


def generate_csv(ads, output_path):
    print("\n📄 Gerando CSV do catálogo Meta...")

    headers = [
        "id", "title", "description", "availability", "condition",
        "price", "link", "image_link", "brand",
        "google_product_category", "age_group", "gender",
        "shipping", "product_tags[0]", "product_tags[1]",
        "video[0].url"
    ]

    rows = []
    for ad in ads:
        rows.append({
            "id": ad,
            "title": ad,
            "description": "leanzene",
            "availability": "in stock",
            "condition": "new",
            "price": "1.00 USD",
            "link": "https://thejournal.news/",
            "image_link": f"{PAGES_URL}/creatives/{ad}.jpg",
            "brand": "leanzene",
            "google_product_category": "Health & Beauty",
            "age_group": "adult",
            "gender": "female",
            "shipping": "US::Standard:0.00 USD",
            "product_tags[0]": "gelatin trick",
            "product_tags[1]": "weight loss",
            "video[0].url": f"{R2_URL}/{ad}.mp4",
        })

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    print(f"  ✓ CSV salvo em: {output_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", required=True, help="Pasta com os criativos (Ad1.jpg, Ad1.mp4, ...)")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.exists():
        print(f"Pasta não encontrada: {folder}")
        sys.exit(1)

    images = sorted(folder.glob("Ad*.jpg"))
    videos = sorted(folder.glob("Ad*.mp4"))

    if not images and not videos:
        print("Nenhum arquivo Ad*.jpg ou Ad*.mp4 encontrado na pasta.")
        sys.exit(1)

    print(f"Encontrados: {len(images)} imagens | {len(videos)} vídeos")

    ads = sorted(set(
        [f.stem for f in images] + [f.stem for f in videos]
    ), key=lambda x: int(x.replace("Ad", "")))

    if images:
        upload_images(images)

    if videos:
        upload_videos(videos)

    csv_path = folder / "catalog_meta.csv"
    generate_csv(ads, csv_path)

    print(f"""
╔══════════════════════════════════════════════════════╗
║  CONCLUÍDO                                           ║
╠══════════════════════════════════════════════════════╣
║  Imagens → {PAGES_URL}/creatives/Ad1.jpg
║  Vídeos  → {R2_URL}/Ad1.mp4
║  CSV     → {csv_path}
╚══════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    main()
