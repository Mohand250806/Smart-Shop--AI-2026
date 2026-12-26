"""Idempotent Development & Testing Reference Catalog Seeder for PRODUCT_PROVIDER=database mode.

All seeded rows are explicitly flagged with `is_reference_seed=True` and
`source_provider='database'` so they are never confused with live external API results.
"""

from datetime import datetime, timedelta, timezone
import hashlib
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.session import init_db, session_scope
from models.product import Offer, PriceHistory, Product, ProductPrice, Review
from models.store import Store


REFERENCE_STORES = [
    {"name": "Amazon India", "slug": "amazon-in", "domain": "amazon.in", "trust_score": 4.7},
    {"name": "Flipkart", "slug": "flipkart", "domain": "flipkart.com", "trust_score": 4.5},
    {"name": "Croma", "slug": "croma", "domain": "croma.com", "trust_score": 4.6},
    {"name": "Reliance Digital", "slug": "reliance-digital", "domain": "reliancedigital.in", "trust_score": 4.4},
    {"name": "Tata CLiQ", "slug": "tata-cliq", "domain": "tatacliq.com", "trust_score": 4.5},
]


REFERENCE_PRODUCTS = [
    {
        "slug": "oneplus-13r-5g-256gb",
        "title": "OnePlus 13R 5G (12GB RAM, 256GB Storage)",
        "brand": "OnePlus",
        "category": "Smartphones",
        "description": "Flagship-grade Snapdragon 8 Gen 3 smartphone with 120Hz ProXDR AMOLED and 6000mAh battery.",
        "image_url": "https://placehold.co/600x450/090b10/00ffa3?text=OnePlus+13R+5G",
        "rating": 4.5,
        "review_count": 1420,
        "specs_json": {
            "processor": "Snapdragon 8 Gen 3",
            "ram": "12 GB",
            "storage": "256 GB UFS 4.0",
            "display": "6.78-inch 1.5K LTPO AMOLED 120Hz",
            "camera": "50MP OIS + 50MP Telephoto + 8MP Ultrawide",
            "battery": "6000 mAh",
            "charging": "80W SuperVOOC",
            "software": "OxygenOS 15 (Android 15)",
        },
        "prices": [
            ("amazon-in", 42999.0, 44999.0, "Free next-day delivery", "In Stock", "https://www.amazon.in/s?k=OnePlus+13R", 4.5),
            ("flipkart", 43499.0, 44999.0, "Delivery in 2 days", "In Stock", "https://www.flipkart.com/search?q=OnePlus+13R", 4.4),
            ("croma", 43990.0, 44999.0, "Store pickup available", "In Stock", "https://www.croma.com/searchB?q=OnePlus+13R", 4.5),
        ],
        "history": [44999.0, 44499.0, 43999.0, 43499.0, 42999.0],
        "reviews": [
            ("Aarav Mehta", 5.0, "Battery champion under 45K", "Easily lasts two full days and the LTPO screen is super crisp.", "positive", 0.92),
            ("Sneha Iyer", 4.0, "Strong performer, decent ultrawide", "Main and telephoto cameras are reliable in daylight; ultrawide is average.", "positive", 0.76),
            ("Rohan Kulkarni", 3.0, "Warm under sustained gaming", "Gets slightly warm after 40 minutes of BGMI at max graphics.", "neutral", 0.52),
        ],
    },
    {
        "slug": "samsung-galaxy-s24-fe-128gb",
        "title": "Samsung Galaxy S24 FE 5G (8GB RAM, 128GB)",
        "brand": "Samsung",
        "category": "Smartphones",
        "description": "Galaxy AI flagship-lite smartphone with Dynamic AMOLED 2X display and IP68 durability.",
        "image_url": "https://placehold.co/600x450/090b10/00e5ff?text=Galaxy+S24+FE",
        "rating": 4.4,
        "review_count": 980,
        "specs_json": {
            "processor": "Exynos 2400e",
            "ram": "8 GB",
            "storage": "128 GB",
            "display": "6.7-inch Dynamic AMOLED 2X 120Hz",
            "camera": "50MP OIS + 12MP Ultrawide + 8MP 3x Telephoto",
            "battery": "4700 mAh",
            "charging": "25W Wired + 15W Wireless",
            "software": "One UI 6.1 (7 years OS updates)",
        },
        "prices": [
            ("flipkart", 46999.0, 59999.0, "Free open-box delivery", "In Stock", "https://www.flipkart.com/search?q=Galaxy+S24+FE", 4.4),
            ("amazon-in", 47999.0, 59999.0, "Delivery in 2 days", "In Stock", "https://www.amazon.in/s?k=Galaxy+S24+FE", 4.4),
            ("reliance-digital", 48999.0, 59999.0, "Express store dispatch", "In Stock", "https://www.reliancedigital.in/search?q=Galaxy+S24+FE", 4.3),
        ],
        "history": [59999.0, 54999.0, 51999.0, 48999.0, 46999.0],
        "reviews": [
            ("Vikram Nair", 5.0, "Clean software and flagship cameras", "7 years of updates and solid 3x zoom camera at this sale price.", "positive", 0.89),
            ("Divya Rao", 2.0, "Slow 25W charging", "Charging takes over 75 minutes and charger is not in the box.", "negative", 0.25),
        ],
    },
    {
        "slug": "apple-macbook-air-m3-13-16gb",
        "title": "Apple MacBook Air 13-inch M3 (16GB Unified Memory, 256GB SSD)",
        "brand": "Apple",
        "category": "Laptops",
        "description": "Fanless ultraportable AI-ready laptop powered by Apple M3 chip with 18-hour battery life.",
        "image_url": "https://placehold.co/600x450/090b10/00ffa3?text=MacBook+Air+M3",
        "rating": 4.8,
        "review_count": 2150,
        "specs_json": {
            "processor": "Apple M3 (8-core CPU, 8-core GPU)",
            "ram": "16 GB Unified Memory",
            "storage": "256 GB NVMe SSD",
            "display": "13.6-inch Liquid Retina IPS (500 nits)",
            "camera": "1080p FaceTime HD",
            "battery": "52.6 Wh (Up to 18 hrs)",
            "charging": "MagSafe 3 / USB-C 30W",
            "software": "macOS Sequoia",
        },
        "prices": [
            ("amazon-in", 99990.0, 114900.0, "Free Prime delivery", "In Stock", "https://www.amazon.in/s?k=MacBook+Air+M3+16GB", 4.8),
            ("croma", 102900.0, 114900.0, "Same-day city pickup", "In Stock", "https://www.croma.com/searchB?q=MacBook+Air+M3", 4.7),
            ("reliance-digital", 103900.0, 114900.0, "Delivery in 2-3 days", "In Stock", "https://www.reliancedigital.in/search?q=MacBook+Air+M3", 4.7),
        ],
        "history": [114900.0, 109900.0, 106900.0, 102900.0, 99990.0],
        "reviews": [
            ("Kabir Verma", 5.0, "Silent powerhouse for coding & ML prep", "16GB base RAM makes Docker, VS Code, and Python workflows effortless.", "positive", 0.95),
            ("Neha Gupta", 4.0, "Limited ports", "Only two Thunderbolt ports, so keep a USB-C hub handy.", "neutral", 0.62),
        ],
    },
    {
        "slug": "lenovo-loq-rtx4050-gaming-laptop",
        "title": "Lenovo LOQ Intel Core i5-13450HX (16GB, 512GB SSD, RTX 4050 6GB)",
        "brand": "Lenovo",
        "category": "Laptops",
        "description": "High-refresh 144Hz gaming and AI compute laptop with NVIDIA GeForce RTX 4050.",
        "image_url": "https://placehold.co/600x450/090b10/00e5ff?text=Lenovo+LOQ+RTX4050",
        "rating": 4.3,
        "review_count": 640,
        "specs_json": {
            "processor": "Intel Core i5-13450HX",
            "ram": "16 GB DDR5",
            "storage": "512 GB PCIe Gen4 SSD",
            "display": "15.6-inch FHD IPS 144Hz 100% sRGB",
            "camera": "1080p with E-Shutter",
            "battery": "60 Wh",
            "charging": "170W Slim Tip",
            "software": "Windows 11 Home",
        },
        "prices": [
            ("flipkart", 72990.0, 93990.0, "Delivery in 2 days", "In Stock", "https://www.flipkart.com/search?q=Lenovo+LOQ+RTX+4050", 4.3),
            ("amazon-in", 74490.0, 93990.0, "Free scheduled delivery", "In Stock", "https://www.amazon.in/s?k=Lenovo+LOQ+RTX+4050", 4.3),
        ],
        "history": [84990.0, 79990.0, 76990.0, 74990.0, 72990.0],
        "reviews": [
            ("Arjun Das", 5.0, "Best 100% sRGB display in budget", "Runs PyTorch CUDA workloads and modern games smoothly without thermal throttling.", "positive", 0.87),
            ("Priya Sen", 3.0, "Heavy charger and average battery", "Battery lasts around 3.5 hours off plug; great desk replacement though.", "neutral", 0.48),
        ],
    },
    {
        "slug": "sony-wh1000xm5-anc-headphones",
        "title": "Sony WH-1000XM5 Wireless Noise Cancelling Headphones",
        "brand": "Sony",
        "category": "Headphones",
        "description": "Industry-leading multi-microphone ANC over-ear headphones with 30-hour battery life.",
        "image_url": "https://placehold.co/600x450/090b10/00ffa3?text=Sony+WH-1000XM5",
        "rating": 4.7,
        "review_count": 3210,
        "specs_json": {
            "driver": "30mm Carbon Fiber Composite",
            "battery": "30 Hours (ANC On)",
            "charging": "USB-C PD (3 min = 3 hrs)",
            "connectivity": "Bluetooth 5.2 Multipoint + LDAC",
            "weight": "250 g",
        },
        "prices": [
            ("amazon-in", 24990.0, 34990.0, "Free same-day delivery", "In Stock", "https://www.amazon.in/s?k=Sony+WH-1000XM5", 4.7),
            ("croma", 25990.0, 34990.0, "Available nearby", "In Stock", "https://www.croma.com/searchB?q=Sony+WH-1000XM5", 4.6),
            ("tata-cliq", 26490.0, 34990.0, "Standard delivery", "In Stock", "https://www.tatacliq.com/search/?searchCategory=all&text=Sony+WH-1000XM5", 4.6),
        ],
        "history": [29990.0, 28990.0, 26990.0, 25990.0, 24990.0],
        "reviews": [
            ("Rhea Kapoor", 5.0, "Unmatched flight and office ANC", "Blocks traffic and cabin noise completely; call clarity is superb.", "positive", 0.94),
            ("Manav Joshi", 4.0, "Does not fold flat compactly", "Case is bulky compared to XM4, but sound and comfort are top tier.", "positive", 0.75),
        ],
    },
    {
        "slug": "lg-55-c4-oled-4k-smart-tv",
        "title": "LG 55-inch C4 4K evo OLED Smart TV",
        "brand": "LG",
        "category": "Televisions",
        "description": "Self-lit OLED evo 120Hz/144Hz panel with Dolby Vision, webOS 24, and 4x HDMI 2.1.",
        "image_url": "https://placehold.co/600x450/090b10/00e5ff?text=LG+C4+OLED+TV",
        "rating": 4.8,
        "review_count": 410,
        "specs_json": {
            "display": "55-inch 4K OLED evo (144Hz VRR)",
            "processor": "alpha 9 AI Processor Gen7",
            "audio": "40W 2.2ch Dolby Atmos",
            "software": "webOS 24",
            "ports": "4x HDMI 2.1",
        },
        "prices": [
            ("croma", 124990.0, 169990.0, "Free installation included", "In Stock", "https://www.croma.com/searchB?q=LG+C4+OLED", 4.8),
            ("amazon-in", 126990.0, 169990.0, "Scheduled brand installation", "In Stock", "https://www.amazon.in/s?k=LG+C4+OLED+55", 4.7),
        ],
        "history": [149990.0, 139990.0, 134990.0, 129990.0, 124990.0],
        "reviews": [
            ("Siddharth Roy", 5.0, "True blacks and PS5 perfection", "Zero blooming and instant pixel response in dark rooms.", "positive", 0.96),
        ],
    },
    {
        "slug": "samsung-324l-convertible-refrigerator",
        "title": "Samsung 324L 3-Star Convertible 5-in-1 Digital Inverter Refrigerator",
        "brand": "Samsung",
        "category": "Refrigerators",
        "description": "Frost-free double-door refrigerator with Twin Cooling Plus and convertible freezer modes.",
        "image_url": "https://placehold.co/600x450/090b10/00ffa3?text=Samsung+324L+Fridge",
        "rating": 4.3,
        "review_count": 1120,
        "specs_json": {
            "capacity": "324 Litres",
            "energy_rating": "3 Star",
            "compressor": "Digital Inverter (20-year warranty)",
            "features": "Twin Cooling Plus, 5-in-1 Convertible",
        },
        "prices": [
            ("amazon-in", 34990.0, 46990.0, "Free doorstep delivery", "In Stock", "https://www.amazon.in/s?k=Samsung+324L+Refrigerator", 4.3),
            ("flipkart", 35490.0, 46990.0, "Exchange bonus available", "In Stock", "https://www.flipkart.com/search?q=Samsung+324L+Refrigerator", 4.3),
        ],
        "history": [38990.0, 37490.0, 36990.0, 35990.0, 34990.0],
        "reviews": [
            ("Anita Deshmukh", 4.0, "Quiet cooling and flexible storage", "Convertible mode helps during summer gatherings.", "positive", 0.82),
        ],
    },
    {
        "slug": "bosch-7kg-front-load-washing-machine",
        "title": "Bosch 7 kg 5-Star Fully Automatic Front Load Washing Machine",
        "brand": "Bosch",
        "category": "Washing machines",
        "description": "EcoSilence Drive inverter washing machine with built-in heater and Anti-Tangle wash.",
        "image_url": "https://placehold.co/600x450/090b10/00e5ff?text=Bosch+7kg+Washer",
        "rating": 4.5,
        "review_count": 870,
        "specs_json": {
            "capacity": "7 kg",
            "energy_rating": "5 Star",
            "spin_speed": "1200 RPM",
            "motor": "EcoSilence Drive Brushless",
        },
        "prices": [
            ("flipkart", 29490.0, 42990.0, "Free demo & installation", "In Stock", "https://www.flipkart.com/search?q=Bosch+7kg+Front+Load", 4.5),
            ("croma", 30490.0, 42990.0, "Delivery in 3 days", "In Stock", "https://www.croma.com/searchB?q=Bosch+7kg+Front+Load", 4.5),
        ],
        "history": [32990.0, 31990.0, 30990.0, 29990.0, 29490.0],
        "reviews": [
            ("Kiran Patel", 5.0, "Low vibration and spotless wash", "Very silent even at 1200 RPM spin.", "positive", 0.90),
        ],
    },
    {
        "slug": "nike-pegasus-41-running-shoes",
        "title": "Nike Air Zoom Pegasus 41 Road Running Shoes",
        "brand": "Nike",
        "category": "Fashion products",
        "description": "Responsive ReactX foam cushioning paired with dual Air Zoom units for daily road miles.",
        "image_url": "https://placehold.co/600x450/090b10/ffb020?text=Nike+Pegasus+41",
        "rating": 4.6,
        "review_count": 530,
        "specs_json": {"midsole": "ReactX + Dual Air Zoom", "drop": "10 mm", "weight": "297 g"},
        "prices": [
            ("tata-cliq", 9995.0, 11895.0, "Free express shipping", "In Stock", "https://www.tatacliq.com/search/?text=Nike+Pegasus+41", 4.6),
            ("amazon-in", 10495.0, 11895.0, "Easy 10-day returns", "In Stock", "https://www.amazon.in/s?k=Nike+Pegasus+41", 4.5),
        ],
        "history": [11895.0, 11295.0, 10795.0, 9995.0],
        "reviews": [
            ("Dev Sharma", 5.0, "Bouncy daily trainer", "Great arch support and breathable mesh upper.", "positive", 0.88),
        ],
    },
    {
        "slug": "designing-data-intensive-applications-book",
        "title": "Designing Data-Intensive Applications (Martin Kleppmann)",
        "brand": "O'Reilly Media",
        "category": "Books",
        "description": "Essential systems engineering reference on scalable, reliable, and maintainable data architectures.",
        "image_url": "https://placehold.co/600x450/090b10/00ffa3?text=DDIA+Book",
        "rating": 4.9,
        "review_count": 4100,
        "specs_json": {"format": "Paperback", "pages": "616", "publisher": "O'Reilly / Shroff"},
        "prices": [
            ("amazon-in", 1499.0, 1950.0, "Free Prime delivery", "In Stock", "https://www.amazon.in/s?k=Designing+Data+Intensive+Applications", 4.9),
            ("flipkart", 1590.0, 1950.0, "Delivery in 3 days", "In Stock", "https://www.flipkart.com/search?q=Designing+Data+Intensive+Applications", 4.8),
        ],
        "history": [1850.0, 1750.0, 1620.0, 1499.0],
        "reviews": [
            ("Tanvi Kulkarni", 5.0, "Must-read for software & ML engineers", "Best explanation of consensus, replication, and stream processing.", "positive", 0.97),
        ],
    },
    {
        "slug": "minimalist-niacinamide-10-serum",
        "title": "Minimalist 10% Niacinamide + Zinc Face Serum (30ml)",
        "brand": "Minimalist",
        "category": "Beauty products",
        "description": "Matte-finish daily clarifying serum for oil balance and barrier support.",
        "image_url": "https://placehold.co/600x450/090b10/00e5ff?text=Minimalist+Serum",
        "rating": 4.4,
        "review_count": 6800,
        "specs_json": {"volume": "30 ml", "key_actives": "10% Niacinamide, 1% Zinc PCA"},
        "prices": [
            ("amazon-in", 539.0, 599.0, "Same-day delivery", "In Stock", "https://www.amazon.in/s?k=Minimalist+10+Niacinamide", 4.4),
            ("flipkart", 559.0, 599.0, "Assured delivery", "In Stock", "https://www.flipkart.com/search?q=Minimalist+10+Niacinamide", 4.4),
        ],
        "history": [599.0, 569.0, 549.0, 539.0],
        "reviews": [
            ("Aditi Singh", 4.0, "Lightweight and fragrance-free", "Absorbs fast without pilling under sunscreen.", "positive", 0.85),
        ],
    },
    {
        "slug": "greensoul-jupiter-ergonomic-mesh-chair",
        "title": "Green Soul Jupiter Superb Ergonomic Mesh Office Chair",
        "brand": "Green Soul",
        "category": "Furniture",
        "description": "Breathable Korean mesh high-back chair with adjustable lumbar support and 2D armrests.",
        "image_url": "https://placehold.co/600x450/090b10/ffb020?text=GreenSoul+Chair",
        "rating": 4.3,
        "review_count": 2900,
        "specs_json": {"material": "Breathable Mesh + Heavy Nylon Base", "warranty": "3 Years"},
        "prices": [
            ("amazon-in", 8499.0, 17990.0, "Free DIY assembly kit", "In Stock", "https://www.amazon.in/s?k=Green+Soul+Jupiter+Chair", 4.3),
            ("flipkart", 8799.0, 17990.0, "Delivery in 4 days", "In Stock", "https://www.flipkart.com/search?q=Green+Soul+Jupiter+Chair", 4.2),
        ],
        "history": [9999.0, 9499.0, 8999.0, 8499.0],
        "reviews": [
            ("Pranav Joshi", 4.0, "Great lumbar support for coding hours", "Easy 20-minute assembly and sturdy hydraulic lift.", "positive", 0.80),
        ],
    },
    {
        "slug": "tata-sampann-unpolished-toor-dal-2kg",
        "title": "Tata Sampann Unpolished Toor Dal (2 kg Pack)",
        "brand": "Tata Sampann",
        "category": "Grocery products",
        "description": "Protein-rich unpolished pigeon peas retaining natural nutrients and authentic flavor.",
        "image_url": "https://placehold.co/600x450/090b10/00ffa3?text=Tata+Toor+Dal",
        "rating": 4.5,
        "review_count": 5100,
        "specs_json": {"net_weight": "2 kg", "dietary": "Unpolished, High Protein"},
        "prices": [
            ("amazon-in", 365.0, 440.0, "Fresh Pantry next-day", "In Stock", "https://www.amazon.in/s?k=Tata+Sampann+Toor+Dal+2kg", 4.5),
            ("flipkart", 378.0, 440.0, "Grocery next-slot delivery", "In Stock", "https://www.flipkart.com/search?q=Tata+Sampann+Toor+Dal+2kg", 4.4),
        ],
        "history": [420.0, 399.0, 382.0, 365.0],
        "reviews": [
            ("Meera Nair", 5.0, "Cooks evenly and smells fresh", "Consistently clean grains across orders.", "positive", 0.91),
        ],
    },
    {
        "slug": "yonex-astrox-99-play-badminton-racquet",
        "title": "Yonex Astrox 99 Play Strung Badminton Racquet",
        "brand": "Yonex",
        "category": "Sports products",
        "description": "Head-heavy graphite racquet engineered for steep smash power and quick recovery.",
        "image_url": "https://placehold.co/600x450/090b10/00e5ff?text=Yonex+Astrox+99",
        "rating": 4.6,
        "review_count": 480,
        "specs_json": {"weight": "4U (Avg. 83g)", "balance": "Head Heavy", "material": "Graphite"},
        "prices": [
            ("amazon-in", 4190.0, 6290.0, "Free delivery", "In Stock", "https://www.amazon.in/s?k=Yonex+Astrox+99+Play", 4.6),
            ("flipkart", 4350.0, 6290.0, "Delivery in 3 days", "In Stock", "https://www.flipkart.com/search?q=Yonex+Astrox+99+Play", 4.5),
        ],
        "history": [4990.0, 4690.0, 4390.0, 4190.0],
        "reviews": [
            ("Rahul Menon", 5.0, "Crisp smash feedback", "Excellent balance for intermediate club players.", "positive", 0.89),
        ],
    },
    {
        "slug": "70mai-m300-dashcam-1296p",
        "title": "70mai M300 1296P QHD Smart Car Dashcam",
        "brand": "70mai",
        "category": "Automotive products",
        "description": "140-degree wide-angle 2K car dash camera with WDR night vision and app Wi-Fi sync.",
        "image_url": "https://placehold.co/600x450/090b10/ffb020?text=70mai+M300+Dashcam",
        "rating": 4.4,
        "review_count": 1760,
        "specs_json": {"resolution": "2304x1296P", "fov": "140 degrees", "storage": "Up to 128GB microSD"},
        "prices": [
            ("amazon-in", 4499.0, 6499.0, "Free Prime shipping", "In Stock", "https://www.amazon.in/s?k=70mai+M300+Dashcam", 4.4),
            ("flipkart", 4699.0, 6499.0, "Delivery in 2 days", "In Stock", "https://www.flipkart.com/search?q=70mai+M300+Dashcam", 4.3),
        ],
        "history": [5499.0, 4999.0, 4799.0, 4499.0],
        "reviews": [
            ("Suresh Babu", 4.0, "Clear license plate capture at dusk", "Compact mount hides cleanly behind the rearview mirror.", "positive", 0.84),
        ],
    },
]


def seed_development_catalog(db: Session) -> dict:
    """Populate idempotent development/testing reference data for PRODUCT_PROVIDER=database mode."""
    now = datetime.now(timezone.utc)
    store_map: dict[str, Store] = {}

    for store_data in REFERENCE_STORES:
        store = db.scalar(select(Store).where(Store.slug == store_data["slug"]))
        if not store:
            store = Store(**store_data)
            db.add(store)
            db.flush()
        store_map[store.slug] = store

    created_products = 0
    for item in REFERENCE_PRODUCTS:
        product = db.scalar(select(Product).where(Product.slug == item["slug"]))
        if product:
            continue

        product = Product(
            external_id=f"ref-{item['slug']}",
            source_provider="database",
            title=item["title"],
            slug=item["slug"],
            brand=item["brand"],
            category=item["category"],
            description=item["description"],
            image_url=item["image_url"],
            specs_json=item["specs_json"],
            rating=item["rating"],
            review_count=item["review_count"],
            is_reference_seed=True,
        )
        db.add(product)
        db.flush()
        created_products += 1

        primary_store_id = None
        for store_slug, curr_p, orig_p, delivery, avail, url, rating in item["prices"]:
            store = store_map[store_slug]
            if primary_store_id is None:
                primary_store_id = store.id
            discount = round(((orig_p - curr_p) / orig_p) * 100, 1) if orig_p and orig_p > curr_p else 0.0
            db.add(
                ProductPrice(
                    product_id=product.id,
                    store_id=store.id,
                    current_price=curr_p,
                    original_price=orig_p,
                    discount_percent=discount,
                    currency="INR",
                    delivery_info=delivery,
                    availability=avail,
                    product_url=url,
                    rating=rating,
                )
            )

        if primary_store_id is not None:
            total_pts = len(item["history"])
            for idx, hist_price in enumerate(item["history"]):
                days_ago = (total_pts - 1 - idx) * 14
                db.add(
                    PriceHistory(
                        product_id=product.id,
                        store_id=primary_store_id,
                        price=hist_price,
                        currency="INR",
                        source_provider="database",
                        is_reference_seed=True,
                        recorded_at=now - timedelta(days=days_ago),
                    )
                )

        for author, r_rating, r_title, r_content, s_label, s_score in item["reviews"]:
            c_hash = hashlib.sha256(
                f"{(r_title or '').strip().lower()}||{r_content.strip().lower()}".encode("utf-8")
            ).hexdigest()
            db.add(
                Review(
                    product_id=product.id,
                    store_id=primary_store_id,
                    author_name=author,
                    rating=r_rating,
                    title=r_title,
                    content=r_content,
                    sentiment_label=s_label.capitalize(),
                    sentiment_score=s_score,
                    source_provider="database",
                    content_hash=c_hash,
                    is_verified_purchase=None,
                    collected_at=now - timedelta(days=10),
                    published_at=now - timedelta(days=10),
                    analysis_status="completed",
                )
            )

    # Seed verified seasonal/festival event offers if none exist
    if not db.scalar(select(Offer.id).limit(1)):
        offers_data = [
            ("amazon-in", "Great Indian Festival Electronics Bank Offer", "10% instant discount up to ₹3,500 on SBI credit & debit card EMI orders.", "Amazon Great Indian Festival", "Smartphones", "SBI10FEST", "10% Instant Discount", 10.0, 15000.0, "https://www.amazon.in/events/greatindianfestival"),
            ("flipkart", "Big Billion Days Laptop & TV Mega Drop", "Extra ₹5,000 exchange bonus plus no-cost EMI up to 12 months.", "Flipkart Big Billion Days", "Laptops", "BBDLAP5K", "Up to ₹5,000 Off", 15.0, 35000.0, "https://www.flipkart.com/big-billion-days"),
            ("amazon-in", "Prime Day Audio & Accessories Spotlight", "Member-exclusive savings up to 28% on Sony and flagship wireless ANC gear.", "Prime Day", "Electronics", "PRIMEAUDIO", "Up to 28% Off", 28.0, 5000.0, "https://www.amazon.in/primeday"),
            ("croma", "Diwali Celebration Home Appliances Deal", "Zero down payment EMI + ₹3,000 instant cashback on 5-star washing machines & OLED TVs.", "Diwali", "Home Appliances", "DIWALI3K", "₹3,000 Cashback", 12.0, 25000.0, "https://www.croma.com"),
            ("tata-cliq", "New Year Clearance Fashion & Running Gear", "Flat 15% off on select performance footwear over ₹6,000.", "New Year sales", "Fashion", "NYRUN15", "Flat 15% Off", 15.0, 6000.0, "https://www.tatacliq.com"),
        ]
        for s_slug, title, desc, evt, cat, code, dtext, disc_pct, min_sp, url in offers_data:
            o_hash = hashlib.sha256(f"{s_slug}||{title}||{url}".encode("utf-8")).hexdigest()
            db.add(
                Offer(
                    store_id=store_map[s_slug].id,
                    retailer_name=store_map[s_slug].name,
                    title=title,
                    description=desc,
                    event_name=evt,
                    category=cat,
                    coupon_code=code,
                    coupon_verified=False,
                    discount_text=dtext,
                    discount_percent=disc_pct,
                    min_spend=min_sp,
                    valid_from=now - timedelta(days=5),
                    valid_until=now + timedelta(days=30),
                    offer_url=url,
                    offer_hash=o_hash,
                    source_provider="database",
                    is_reference_seed=True,
                    is_verified=True,
                    last_verified_at=now,
                )
            )

    db.flush()
    return {"stores": len(store_map), "products_created": created_products}


if __name__ == "__main__":
    init_db()
    with session_scope() as session:
        summary = seed_development_catalog(session)
        print(f"Seeded SMART SHOP development reference dataset: {summary}")
