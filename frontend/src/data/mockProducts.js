// Rich, realistic mock catalog for SmartShop AI
// Categories: Audio, Workspace, Home, Apparel
// Each product includes 90-day price history, verified sentiment scores, technical specs, pros/cons, and buy forecasts.

export const MOCK_PRODUCTS = [
  {
    id: 'prod-sony-xm5',
    name: 'Sony WH-1000XM5 Wireless Noise-Cancelling Headphones',
    brand: 'Sony',
    category: 'Audio',
    price: 328,
    originalPrice: 399,
    discountPercent: 18,
    matchScore: 98,
    rating: 4.9,
    reviewCount: 1420,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=80',
    tags: ['anc', 'wireless', 'audiophile', 'travel', 'wfh', 'headphones', 'bluetooth'],
    sceneTags: ['Flight Carry-On', 'Minimalist Desk'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 94,
      reason: 'Historical low detected. Prime seasonal pricing with 94% price rebound certainty within 14 days.',
      urgency: 'high',
      targetWaitPrice: null
    },
    historicalLow: 328,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 399 },
      { day: 75, date: 'Sep 09', price: 398 },
      { day: 60, date: 'Sep 24', price: 379 },
      { day: 45, date: 'Oct 09', price: 379 },
      { day: 30, date: 'Oct 24', price: 358 },
      { day: 15, date: 'Nov 08', price: 348 },
      { day: 7, date: 'Nov 16', price: 338 },
      { day: 0, date: 'Today', price: 328 }
    ],
    sentiment: {
      positivePercent: 96,
      summary: '96% Positive • 1,420 Verified Reviews',
      topPros: [
        'Industry-leading 8-microphone ANC with Auto NC Optimizer',
        'Featherweight 250g headband for all-day pressure-free wear',
        '30-hour battery life with 3-minute quick-charge (3 hrs playback)'
      ],
      topCons: [
        'Does not fold as compactly as predecessor WH-1000XM4',
        'Touch gesture sensitivity can be temperamental in misty weather'
      ]
    },
    specs: {
      'Driver Unit': '30mm Carbon Fiber Composite',
      'Battery Life': '30 Hours (ANC On) / 40 Hours (ANC Off)',
      'Weight': '250 grams (8.8 oz)',
      'Connectivity': 'Bluetooth 5.2 / Multipoint (2 devices)',
      'Audio Codecs': 'LDAC, AAC, SBC, DSEE Extreme',
      'Microphones': '8 Beamforming Mic Array'
    },
    synergyPair: {
      id: 'prod-headphone-stand',
      name: 'Precision Aluminum Headphone Desk Stand',
      brand: 'Kanto',
      price: 34,
      originalPrice: 42,
      image: 'https://images.unsplash.com/photo-1584679109597-c656b19974c9?auto=format&fit=crop&w=600&q=80',
      reason: '94% of buyers pair this to preserve ear cushion memory foam and elevate desk acoustics.'
    }
  },
  {
    id: 'prod-herman-embody',
    name: 'Herman Miller Embody Ergonomic Task Chair',
    brand: 'Herman Miller',
    category: 'Workspace',
    price: 1445,
    originalPrice: 1795,
    discountPercent: 19,
    matchScore: 97,
    rating: 4.9,
    reviewCount: 840,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1580481077195-c3a821a5060f?auto=format&fit=crop&w=900&q=80',
    tags: ['chair', 'ergonomic', 'wfh', 'desk', 'workspace', 'office'],
    sceneTags: ['Minimalist Desk'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 91,
      reason: 'Annual ergonomic fleet clearance. Current price is the lowest recorded in 6 months.',
      urgency: 'high',
      targetWaitPrice: null
    },
    historicalLow: 1445,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 1795 },
      { day: 75, date: 'Sep 09', price: 1795 },
      { day: 60, date: 'Sep 24', price: 1720 },
      { day: 45, date: 'Oct 09', price: 1680 },
      { day: 30, date: 'Oct 24', price: 1590 },
      { day: 15, date: 'Nov 08', price: 1510 },
      { day: 7, date: 'Nov 16', price: 1480 },
      { day: 0, date: 'Today', price: 1445 }
    ],
    sentiment: {
      positivePercent: 97,
      summary: '97% Positive • 840 Verified Reviews',
      topPros: [
        'Dynamic pixelated matrix conforms seamlessly to micro-spine shifts',
        'Backfit adjustment eliminates lower lumbar fatigue in 10+ hr sprints',
        'Legendary 12-year, 3-shift Herman Miller warranty'
      ],
      topCons: [
        'Significant upfront investment',
        'Armrests offer 2D width/height adjustments, not 3D pivot'
      ]
    },
    specs: {
      'Frame Material': 'Die-cast Aluminum & Titanium Powdercoat',
      'Fabric': 'Sync Breathable Multi-layer Textile',
      'Max Weight Capacity': '300 lbs (136 kg)',
      'Adjustability': 'Pneumatic Height, Tilt Limiter, Backfit, Seat Depth',
      'Warranty': '12-Year Herman Miller Manufacturer Warranty',
      'Certifications': 'Cradle to Cradle Certified Silver'
    },
    synergyPair: {
      id: 'prod-desk-mat',
      name: 'Dual-Sided Vegan Leather Desk Mat',
      brand: 'Grovemade',
      price: 38,
      originalPrice: 48,
      image: 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=600&q=80',
      reason: 'Perfect workstation companion to protect executive desks and damp wrist fatigue.'
    }
  },
  {
    id: 'prod-keychron-q1',
    name: 'Keychron Q1 Pro Wireless Custom Mechanical Keyboard',
    brand: 'Keychron',
    category: 'Workspace',
    price: 198,
    originalPrice: 219,
    discountPercent: 10,
    matchScore: 95,
    rating: 4.8,
    reviewCount: 910,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=900&q=80',
    tags: ['keyboard', 'mechanical', 'custom', 'workspace', 'wireless', 'wfh'],
    sceneTags: ['Minimalist Desk'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 89,
      reason: 'Consistent floor pricing with impending supply bottleneck on pre-lubed Red switches.',
      urgency: 'medium',
      targetWaitPrice: null
    },
    historicalLow: 198,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 219 },
      { day: 75, date: 'Sep 09', price: 219 },
      { day: 60, date: 'Sep 24', price: 215 },
      { day: 45, date: 'Oct 09', price: 209 },
      { day: 30, date: 'Oct 24', price: 209 },
      { day: 15, date: 'Nov 08', price: 205 },
      { day: 7, date: 'Nov 16', price: 198 },
      { day: 0, date: 'Today', price: 198 }
    ],
    sentiment: {
      positivePercent: 94,
      summary: '94% Positive • 910 Verified Reviews',
      topPros: [
        'Full CNC machined 6063 aluminum chassis delivers satisfying deep acoustic thock',
        'Hot-swappable PCB with full open-source QMK/VIA key mapping',
        'Dual OS toggle switches effortlessly between macOS and Windows layouts'
      ],
      topCons: [
        'Hefty 1.7kg desktop weight makes it unsuitable for coffee-shop travel',
        'Stock double-shot KSA keycaps have high sculpted profile'
      ]
    },
    specs: {
      'Chassis': 'Full CNC 6063 Anodized Aluminum',
      'Layout': '75% Compact Exploded Layout (81 Keys)',
      'Switches': 'Keychron K Pro Red (Pre-Lubed Linear)',
      'Battery': '4,000 mAh Li-polymer (Up to 300 hrs without RGB)',
      'Connectivity': 'Bluetooth 5.1 & Type-C Wired (1000Hz Polling)',
      'Keycaps': 'Double-shot PBT Non-shine Through'
    },
    synergyPair: {
      id: 'prod-logi-mx',
      name: 'Logitech MX Master 3S Wireless Mouse',
      brand: 'Logitech',
      price: 99,
      originalPrice: 109,
      image: 'https://images.unsplash.com/photo-1615663245857-ac93bb7c39e7?auto=format&fit=crop&w=600&q=80',
      reason: 'The gold-standard productivity duo: Q1 tactile feel + MX Master precision scrolling.'
    }
  },
  {
    id: 'prod-logi-mx',
    name: 'Logitech MX Master 3S Wireless Performance Mouse',
    brand: 'Logitech',
    category: 'Workspace',
    price: 99,
    originalPrice: 109,
    discountPercent: 9,
    matchScore: 96,
    rating: 4.9,
    reviewCount: 2180,
    isPriceDrop: false,
    image: 'https://images.unsplash.com/photo-1615663245857-ac93bb7c39e7?auto=format&fit=crop&w=900&q=80',
    tags: ['mouse', 'ergonomic', 'workspace', 'productivity', 'wfh'],
    sceneTags: ['Minimalist Desk'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 92,
      reason: 'Price stabilized at fair market threshold; high inventory velocity makes deeper cuts improbable.',
      urgency: 'medium',
      targetWaitPrice: null
    },
    historicalLow: 94,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 109 },
      { day: 75, date: 'Sep 09', price: 109 },
      { day: 60, date: 'Sep 24', price: 105 },
      { day: 45, date: 'Oct 09', price: 105 },
      { day: 30, date: 'Oct 24', price: 99 },
      { day: 15, date: 'Nov 08', price: 99 },
      { day: 7, date: 'Nov 16', price: 99 },
      { day: 0, date: 'Today', price: 99 }
    ],
    sentiment: {
      positivePercent: 95,
      summary: '95% Positive • 2,180 Verified Reviews',
      topPros: [
        'MagSpeed electromagnetic scroll wheel silently flies through 1,000 lines/sec',
        'Quiet Click switches reduce click sound by 90% while keeping tactile feel',
        '8,000 DPI Darkfield sensor tracks reliably even on clear glass tables'
      ],
      topCons: [
        'Sculpted right-handed form factor leaves left-handed users excluded',
        'Custom Logi Options+ software requires continuous background RAM'
      ]
    },
    specs: {
      'Sensor': 'Darkfield High Precision (200 - 8000 DPI)',
      'Battery': '500 mAh (Up to 70 days per full charge; 1-min charge = 3 hrs)',
      'Weight': '141 grams',
      'Buttons': '7 buttons (Left/Right, Back/Forward, App Switch, Wheel Mode, Middle)',
      'Wireless': 'Logi Bolt USB Receiver & Bluetooth Low Energy',
      'Multi-device': 'Flow Cross-computer Control (up to 3 PCs)'
    },
    synergyPair: {
      id: 'prod-desk-mat',
      name: 'Dual-Sided Vegan Leather Desk Mat',
      brand: 'Grovemade',
      price: 38,
      originalPrice: 48,
      image: 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=600&q=80',
      reason: 'Optimizes optical sensor glide speed and prevents desk scuffs.'
    }
  },
  {
    id: 'prod-benq-lightbar',
    name: 'BenQ ScreenBar Halo Wireless Monitor Light Bar',
    brand: 'BenQ',
    category: 'Workspace',
    price: 165,
    originalPrice: 179,
    discountPercent: 8,
    matchScore: 93,
    rating: 4.7,
    reviewCount: 630,
    isPriceDrop: false,
    image: 'https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=900&q=80',
    tags: ['light', 'monitor', 'workspace', 'desk', 'ergonomic', 'wfh'],
    sceneTags: ['Minimalist Desk'],
    buyForecast: {
      verdict: 'WAIT 10 DAYS',
      confidence: 82,
      reason: 'Algorithmic detection indicates seasonal flash promo expected in ~10 days. Target wait price: $149.',
      urgency: 'low',
      targetWaitPrice: 149
    },
    historicalLow: 149,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 179 },
      { day: 75, date: 'Sep 09', price: 179 },
      { day: 60, date: 'Sep 24', price: 175 },
      { day: 45, date: 'Oct 09', price: 172 },
      { day: 30, date: 'Oct 24', price: 169 },
      { day: 15, date: 'Nov 08', price: 169 },
      { day: 7, date: 'Nov 16', price: 165 },
      { day: 0, date: 'Today', price: 165 }
    ],
    sentiment: {
      positivePercent: 92,
      summary: '92% Positive • 630 Verified Reviews',
      topPros: [
        'Patented asymmetrical optical design creates zero monitor screen glare',
        'Integrated rear ambient backlight eases contrast fatigue in dark rooms',
        'Tactile wireless desktop dial with stepless brightness and warmth control'
      ],
      topCons: [
        'Curved ultrawide monitors require included spacer clip adjustments',
        'Wireless dial operates on 3x AAA batteries rather than USB-C recharge'
      ]
    },
    specs: {
      'Illuminance': 'Center 1000 Lux @ 45cm distance',
      'Color Temp': '2700K - 6500K ANSI White spectrum',
      'CRI': 'Ra > 95 True Natural Color Rendition',
      'Power Source': 'USB-A 5V / 1.3A (13W max consumption)',
      'Mounting': 'Gravity counterweight clamp fits 0.7 - 6.0 cm bezels',
      'Backlight': '3-Zone Independent Illumination Control'
    },
    synergyPair: {
      id: 'prod-keychron-q1',
      name: 'Keychron Q1 Pro Mechanical Keyboard',
      brand: 'Keychron',
      price: 198,
      originalPrice: 219,
      image: 'https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=600&q=80',
      reason: 'Evenly illuminates mechanical legends without casting keyboard glare.'
    }
  },
  {
    id: 'prod-fellow-stagg',
    name: 'Fellow Stagg EKG Electric Gooseneck Pour-Over Kettle',
    brand: 'Fellow',
    category: 'Home',
    price: 165,
    originalPrice: 195,
    discountPercent: 15,
    matchScore: 95,
    rating: 4.8,
    reviewCount: 890,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=900&q=80',
    tags: ['coffee', 'kettle', 'kitchen', 'home', 'ritual', 'pour-over'],
    sceneTags: ['Cozy Morning Ritual'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 93,
      reason: 'Direct match for all-time lowest vendor price across verified specialty culinary retailers.',
      urgency: 'high',
      targetWaitPrice: null
    },
    historicalLow: 165,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 195 },
      { day: 75, date: 'Sep 09', price: 195 },
      { day: 60, date: 'Sep 24', price: 189 },
      { day: 45, date: 'Oct 09', price: 185 },
      { day: 30, date: 'Oct 24', price: 179 },
      { day: 15, date: 'Nov 08', price: 172 },
      { day: 7, date: 'Nov 16', price: 169 },
      { day: 0, date: 'Today', price: 165 }
    ],
    sentiment: {
      positivePercent: 96,
      summary: '96% Positive • 890 Verified Reviews',
      topPros: [
        'Fluted gooseneck spout provides millimeter-exact pour stream control',
        'PID variable temperature module maintains 1°F precision for specialty roasts',
        'Built-in brew stopwatch and 60-minute holding temperature mode'
      ],
      topCons: [
        '0.9L volume limits large entertaining tea carafes',
        'Exterior matte black body reaches high touch temperature during boiling'
      ]
    },
    specs: {
      'Volume': '0.9 Liters (30.4 oz) to max fill line',
      'Power': '1200W Rapid Heating Heating Element',
      'Temp Range': '135°F - 212°F (57°C - 100°C)',
      'Material': '304 18/8 Food-grade Stainless Steel',
      'Cord Length': '2.5 feet with hidden cable wrap underneath base',
      'Display': 'Discreet high-contrast digital LCD screen'
    },
    synergyPair: {
      id: 'prod-scandi-throw',
      name: 'Scandinavian Merino Wool Waffle Knit Throw',
      brand: 'HAY Studio',
      price: 115,
      originalPrice: 140,
      image: 'https://images.unsplash.com/photo-1584100936595-c0654b55a2e2?auto=format&fit=crop&w=600&q=80',
      reason: 'The essential cozy morning pairing: artisan brew + warm wool embrace.'
    }
  },
  {
    id: 'prod-bose-qc-ultra',
    name: 'Bose QuietComfort Ultra Spatial Audio Earbuds',
    brand: 'Bose',
    category: 'Audio',
    price: 249,
    originalPrice: 299,
    discountPercent: 17,
    matchScore: 94,
    rating: 4.7,
    reviewCount: 1150,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1590658268037-6bf12165a8df?auto=format&fit=crop&w=900&q=80',
    tags: ['earbuds', 'anc', 'audio', 'wireless', 'travel', 'spatial'],
    sceneTags: ['Flight Carry-On'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 90,
      reason: 'Uncommon $50 manufacturer holiday discount. Strong price retention through year-end.',
      urgency: 'high',
      targetWaitPrice: null
    },
    historicalLow: 249,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 299 },
      { day: 75, date: 'Sep 09', price: 299 },
      { day: 60, date: 'Sep 24', price: 289 },
      { day: 45, date: 'Oct 09', price: 279 },
      { day: 30, date: 'Oct 24', price: 269 },
      { day: 15, date: 'Nov 08', price: 259 },
      { day: 7, date: 'Nov 16', price: 249 },
      { day: 0, date: 'Today', price: 249 }
    ],
    sentiment: {
      positivePercent: 93,
      summary: '93% Positive • 1,150 Verified Reviews',
      topPros: [
        'Bose Immersive Audio projects sound ahead for natural out-of-head stage',
        'CustomTune automatically gauges ear canal acoustics with audible chime',
        'Umbrella-shaped soft silicone tips create comfortable seal without pressure'
      ],
      topCons: [
        'Charging case lacks Qi wireless charging without optional accessory cover',
        'Microphone wind cancellation in loud city streets can sound digitized'
      ]
    },
    specs: {
      'Battery': '6 Hours (Earbuds) + 18 Hours (Charging Case)',
      'Water Resistance': 'IPX4 Sweat and Splash Proof',
      'Bluetooth': '5.3 with Qualcomm Snapdragon Sound aptX Adaptive',
      'Spatial Modes': 'Still (stationary) & Motion (commute/gym)',
      'Weight': '7.7 grams per earbud',
      'Microphones': '4 Microphones per earbud for noise isolation'
    },
    synergyPair: {
      id: 'prod-aer-pouch',
      name: 'Aer Travel Tech Pouch & Cable Organizer',
      brand: 'Aer',
      price: 55,
      originalPrice: 65,
      image: 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=600&q=80',
      reason: 'Organizes charging cables, adaptors, and earbud case in one compact pack.'
    }
  },
  {
    id: 'prod-hue-iris',
    name: 'Philips Hue Iris Smart Ambient Table Lamp',
    brand: 'Philips Hue',
    category: 'Home',
    price: 89,
    originalPrice: 109,
    discountPercent: 18,
    matchScore: 91,
    rating: 4.6,
    reviewCount: 520,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=900&q=80',
    tags: ['lamp', 'ambient', 'smart-home', 'home', 'lighting', 'cozy'],
    sceneTags: ['Cozy Morning Ritual'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 88,
      reason: 'Bundled holiday smart home lighting discount with 88% probability of price rise next week.',
      urgency: 'medium',
      targetWaitPrice: null
    },
    historicalLow: 89,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 109 },
      { day: 75, date: 'Sep 09', price: 109 },
      { day: 60, date: 'Sep 24', price: 105 },
      { day: 45, date: 'Oct 09', price: 99 },
      { day: 30, date: 'Oct 24', price: 99 },
      { day: 15, date: 'Nov 08', price: 92 },
      { day: 7, date: 'Nov 16', price: 89 },
      { day: 0, date: 'Today', price: 89 }
    ],
    sentiment: {
      positivePercent: 91,
      summary: '91% Positive • 520 Verified Reviews',
      topPros: [
        'Translucent body provides deep saturation wall wash with subtle inner ring glow',
        'Ultra-low dimming curve down to 1% creates restful evening wind-down ambiance',
        'Works with Apple HomeKit, Alexa, Google Home, and Matter protocols'
      ],
      topCons: [
        'Requires Philips Hue Bridge for out-of-home remote network automation',
        'Non-detachable power cord'
      ]
    },
    specs: {
      'Luminous Output': '570 Lumens @ 4000K daylight equivalent',
      'Color Gamut': '16 Million Colors + Warm-to-Cool White (2000K - 6500K)',
      'Lifespan': '25,000 Hours (Rated ~15 years at typical use)',
      'Connectivity': 'Bluetooth 4.2 & Zigbee Smart Protocol',
      'Material': 'Polished Copper Metallic Finish & Crystal Acrylic',
      'Dimensions': '8.0\" x 7.4\" x 7.4\"'
    },
    synergyPair: {
      id: 'prod-fellow-stagg',
      name: 'Fellow Stagg EKG Electric Pour-Over Kettle',
      brand: 'Fellow',
      price: 165,
      originalPrice: 195,
      image: 'https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=600&q=80',
      reason: 'Creates the signature golden sunrise ambiance for quiet dawn brew rituals.'
    }
  },
  {
    id: 'prod-aer-pouch',
    name: 'Aer Travel Tech Pouch & Cable Organizer',
    brand: 'Aer',
    category: 'Apparel',
    price: 55,
    originalPrice: 65,
    discountPercent: 15,
    matchScore: 92,
    rating: 4.9,
    reviewCount: 480,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=900&q=80',
    tags: ['travel', 'pouch', 'organizer', 'accessories', 'gear', 'tech-pouch'],
    sceneTags: ['Flight Carry-On'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 86,
      reason: 'Consistent staple price. Direct 15% discount rarely seen outside Black Friday week.',
      urgency: 'medium',
      targetWaitPrice: null
    },
    historicalLow: 55,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 65 },
      { day: 75, date: 'Sep 09', price: 65 },
      { day: 60, date: 'Sep 24', price: 65 },
      { day: 45, date: 'Oct 09', price: 60 },
      { day: 30, date: 'Oct 24', price: 60 },
      { day: 15, date: 'Nov 08', price: 58 },
      { day: 7, date: 'Nov 16', price: 55 },
      { day: 0, date: 'Today', price: 55 }
    ],
    sentiment: {
      positivePercent: 96,
      summary: '96% Positive • 480 Verified Reviews',
      topPros: [
        'Weatherproof 1680D ballistic nylon shield deflects raindrops and terminal scuffs',
        'Origami accordion pockets expand cleanly to organize bulky 140W chargers',
        'Free-standing structured base balances stably on tight airplane tray tables'
      ],
      topCons: [
        'Compact profile can bulge if storing multi-port bulky laptop bricks',
        'Minimal color lineup (primarily Black & Gunmetal)'
      ]
    },
    specs: {
      'Exterior Material': '1680D Cordura Ballistic Nylon with Water-repellent Coating',
      'Zippers': 'Heavy-duty YKK AquaGuard Japanese Zippers',
      'Internal Capacity': '2.1 Liters volume',
      'Pockets': '8 Elastic organizer loops, 2 zippered security pockets, pen slot',
      'Dimensions': '9.5\" L x 6.0\" W x 3.0\" D (24 x 15 x 7.5 cm)',
      'Weight': '280 grams (0.6 lbs)'
    },
    synergyPair: {
      id: 'prod-sony-xm5',
      name: 'Sony WH-1000XM5 Wireless Headphones',
      brand: 'Sony',
      price: 328,
      originalPrice: 399,
      image: 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=600&q=80',
      reason: 'Essential companion for international flyers to store cables, dongles, and flight adapters.'
    }
  },
  {
    id: 'prod-loro-overshirt',
    name: 'Loro Piana Cashmere & Merino Wool Overshirt Jacket',
    brand: 'Loro Piana',
    category: 'Apparel',
    price: 340,
    originalPrice: 425,
    discountPercent: 20,
    matchScore: 91,
    rating: 4.8,
    reviewCount: 340,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=900&q=80',
    tags: ['apparel', 'jacket', 'overshirt', 'luxury', 'cashmere', 'travel'],
    sceneTags: ['Flight Carry-On'],
    buyForecast: {
      verdict: 'WAIT 7 DAYS',
      confidence: 78,
      reason: 'Predicted private seasonal sample sale in ~7 days may drop price to $310.',
      urgency: 'low',
      targetWaitPrice: 310
    },
    historicalLow: 310,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 425 },
      { day: 75, date: 'Sep 09', price: 425 },
      { day: 60, date: 'Sep 24', price: 395 },
      { day: 45, date: 'Oct 09', price: 380 },
      { day: 30, date: 'Oct 24', price: 365 },
      { day: 15, date: 'Nov 08', price: 350 },
      { day: 7, date: 'Nov 16', price: 340 },
      { day: 0, date: 'Today', price: 340 }
    ],
    sentiment: {
      positivePercent: 94,
      summary: '94% Positive • 340 Verified Reviews',
      topPros: [
        'Exquisite Mongolian cashmere with superfine Australian merino wool blend',
        'Natural thermoregulation keeps you comfortable on chilly flights and mild evenings',
        'Italian craftsmanship with horn button hardware and bound interior seams'
      ],
      topCons: [
        'Dry clean only required to preserve fiber softness',
        'Requires proper cedar hanger storage to prevent shoulder dimples'
      ]
    },
    specs: {
      'Fabric Composition': '70% Superfine Merino Wool / 30% Grade-A Cashmere',
      'Fit': 'Tailored Relaxed Layering Overshirt',
      'Buttons': 'Genuine Natural Buffalo Horn Buttons',
      'Pockets': 'Dual Chest Pockets + Concealed Interior Passport Pocket',
      'Origin': 'Master Crafted in Biella, Northern Italy',
      'Care': 'Specialist Dry Clean Only'
    },
    synergyPair: {
      id: 'prod-aer-pouch',
      name: 'Aer Travel Tech Pouch & Cable Organizer',
      brand: 'Aer',
      price: 55,
      originalPrice: 65,
      image: 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=600&q=80',
      reason: 'Slip into the concealed interior pocket of your travel overshirt.'
    }
  },
  {
    id: 'prod-desk-mat',
    name: 'Minimalist Dual-Sided Vegan Leather Desk Mat',
    brand: 'Grovemade',
    category: 'Workspace',
    price: 38,
    originalPrice: 48,
    discountPercent: 21,
    matchScore: 94,
    rating: 4.8,
    reviewCount: 750,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=900&q=80',
    tags: ['desk-mat', 'workspace', 'leather', 'desk', 'minimalist', 'accessories'],
    sceneTags: ['Minimalist Desk'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 95,
      reason: 'Verified clearance price point. High utility bundle-filler to unlock 10% Smart Bundle Discount.',
      urgency: 'high',
      targetWaitPrice: null
    },
    historicalLow: 38,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 48 },
      { day: 75, date: 'Sep 09', price: 48 },
      { day: 60, date: 'Sep 24', price: 46 },
      { day: 45, date: 'Oct 09', price: 44 },
      { day: 30, date: 'Oct 24', price: 42 },
      { day: 15, date: 'Nov 08', price: 40 },
      { day: 7, date: 'Nov 16', price: 38 },
      { day: 0, date: 'Today', price: 38 }
    ],
    sentiment: {
      positivePercent: 95,
      summary: '95% Positive • 750 Verified Reviews',
      topPros: [
        'Waterproof PU leather wipes clean from coffee drops with zero staining',
        'Reversible design lets you switch between Stealth Charcoal and Warm Chestnut',
        'Dampens mechanical keyboard vibrations and protects expensive wood desks'
      ],
      topCons: [
        'Arrives rolled in tube; requires 24 hours under books to lay completely flat',
        'Slight synthetic material scent for the first 48 hours'
      ]
    },
    specs: {
      'Dimensions': '35.4\" x 17.0\" (90 x 43 cm)',
      'Thickness': '2.0 mm Slim Beveled Profile',
      'Surface': 'Dual-Sided Reversible Eco PU Vegan Leather',
      'Cleaning': 'Waterproof / Oil-resistant / Damp-cloth wipeable',
      'Edge': 'Precision Stitched Anti-fray Edge Border',
      'Weight': '420 grams'
    },
    synergyPair: {
      id: 'prod-logi-mx',
      name: 'Logitech MX Master 3S Mouse',
      brand: 'Logitech',
      price: 99,
      originalPrice: 109,
      image: 'https://images.unsplash.com/photo-1615663245857-ac93bb7c39e7?auto=format&fit=crop&w=600&q=80',
      reason: 'Flawless optical tracking across the smooth matte micro-texture.'
    }
  },
  {
    id: 'prod-scandi-throw',
    name: 'Scandinavian Merino Wool Waffle Knit Throw',
    brand: 'HAY Studio',
    category: 'Home',
    price: 115,
    originalPrice: 140,
    discountPercent: 18,
    matchScore: 93,
    rating: 4.9,
    reviewCount: 410,
    isPriceDrop: true,
    image: 'https://images.unsplash.com/photo-1584100936595-c0654b55a2e2?auto=format&fit=crop&w=900&q=80',
    tags: ['blanket', 'throw', 'wool', 'cozy', 'home', 'living', 'merino'],
    sceneTags: ['Cozy Morning Ritual'],
    buyForecast: {
      verdict: 'BUY NOW',
      confidence: 89,
      reason: 'Seasonal home comfort discount. High demand item with low risk of deeper discount.',
      urgency: 'medium',
      targetWaitPrice: null
    },
    historicalLow: 115,
    priceHistory: [
      { day: 90, date: 'Aug 25', price: 140 },
      { day: 75, date: 'Sep 09', price: 140 },
      { day: 60, date: 'Sep 24', price: 135 },
      { day: 45, date: 'Oct 09', price: 130 },
      { day: 30, date: 'Oct 24', price: 125 },
      { day: 15, date: 'Nov 08', price: 120 },
      { day: 7, date: 'Nov 16', price: 115 },
      { day: 0, date: 'Today', price: 115 }
    ],
    sentiment: {
      positivePercent: 97,
      summary: '97% Positive • 410 Verified Reviews',
      topPros: [
        'Deep 3D honeycomb waffle weave traps soothing natural body warmth',
        'OEKO-TEX certified 100% fine merino wool provides itch-free softness',
        'Substantial 950g weight delivers reassuring gentle sensory comfort'
      ],
      topCons: [
        'Requires delicate cold wool wash cycle or professional dry cleaning',
        'Cats or dogs with sharp claws may snag open waffle loops'
      ]
    },
    specs: {
      'Size': '140 x 200 cm (55\" x 79\") Large Lounge Drape',
      'Weight': '950 grams (2.1 lbs)',
      'Material': '100% Pure Extra-fine Merino Wool',
      'Certification': 'OEKO-TEX Standard 100 Class 1',
      'Finish': 'Fringed Short Eyelash Tassel Hem',
      'Colorway': 'Oatmeal Taupe / Heather Grey'
    },
    synergyPair: {
      id: 'prod-fellow-stagg',
      name: 'Fellow Stagg EKG Kettle',
      brand: 'Fellow',
      price: 165,
      originalPrice: 195,
      image: 'https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=600&q=80',
      reason: 'Curl up with warm tea in cozy comfort on slow Sunday mornings.'
    }
  }
];

export const SAMPLE_VISUAL_SCENES = [
  {
    id: 'scene-desk',
    title: 'Minimalist Desk Setup',
    subtitle: 'Ergonomic Productivity Oasis',
    confidence: 97,
    image: 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=800&q=80',
    matchedProductIds: ['prod-keychron-q1', 'prod-logi-mx', 'prod-benq-lightbar', 'prod-desk-mat'],
    description: 'High-contrast clean workspace setup with mechanical peripherals, glare-free lighting, and ergonomic leather surface.'
  },
  {
    id: 'scene-carryon',
    title: 'Flight Carry-On Essentials',
    subtitle: 'Ultra-Lightweight Travel Gear',
    confidence: 95,
    image: 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=800&q=80',
    matchedProductIds: ['prod-sony-xm5', 'prod-aer-pouch', 'prod-bose-qc-ultra', 'prod-loro-overshirt'],
    description: 'Premium curated travel pack for transatlantic flights: ANC audio, weatherproof Cordura organization, and thermo-regulating cashmere.'
  },
  {
    id: 'scene-morning',
    title: 'Cozy Morning Ritual',
    subtitle: 'Artisan Kitchen & Slow Living',
    confidence: 98,
    image: 'https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=800&q=80',
    matchedProductIds: ['prod-fellow-stagg', 'prod-hue-iris', 'prod-scandi-throw'],
    description: 'Calm morning sanctuary featuring precision pour-over temperature control, ambient copper lamp glow, and merino wool comfort.'
  }
];
