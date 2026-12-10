"""Krillion Night Wave: Deep Wave under a moon, glowing title, no jumping shrimp."""
from themes.krillion_wave_dark import theme as deep

theme = {**deep,
    'sky': 'night',
    'page': '#071a30', 'sea': ('#0c2745', '#0b2340', '#081a31'),
    # extra CSS, applied last
    'css': '''
.eye{color:#d6f1ff}
h1{color:#fff;-webkit-text-stroke:3px #fff;text-shadow:0 0 10px #7debff,0 0 28px rgba(79,227,255,.75),0 0 56px rgba(79,227,255,.4)}
.auth{color:#e3f1f8}
.listen{background:#ff8fb5;border:6px solid #ffd3e0;box-shadow:0 0 36px rgba(255,92,138,.45)}
''',
}
