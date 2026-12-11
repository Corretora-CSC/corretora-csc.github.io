# Dados estruturais do site da CSC (só informação pública; nada de titular, processo ou coordenadas)
import math

BASE_URL = "https://corretora-csc.github.io"   # trocar aqui se o endereço final for outro
UPDATED = "2026-12-09"
FX = 5.68              # R$ por US$, fechamento de 07/12/2026
FX_DATE = "2026-12-07"

LANGS = ["pt", "en", "es", "de", "ar", "zh", "ja"]
HREFLANG = {"pt": "pt-BR", "en": "en", "es": "es", "de": "de", "ar": "ar", "zh": "zh-Hans", "ja": "ja"}
HTML_LANG = HREFLANG
OG_LOCALE = {"pt": "pt_BR", "en": "en_US", "es": "es_ES", "de": "de_DE", "ar": "ar_AR", "zh": "zh_CN", "ja": "ja_JP"}
NATIVE = {"pt": "Português", "en": "English", "es": "Español", "de": "Deutsch", "ar": "العربية", "zh": "中文", "ja": "日本語"}
RTL = {"ar"}

CONTACT = {
    "person": "Sandoval Carvalho",
    "phone_display": "+55 (31) 99236-5122",
    "phone_tel": "+5531992365122",
    "email": "sandovalcarvalho10@gmail.com",
    "street": "Praça Sete de Setembro, 5, Matriz",
    "city": "Congonhas",
    "region": "MG",
    "postal": "",
    "country": "BR",
    "cnpj": "32.750.851/0001-48",
}

# Símbolos químicos e números atômicos para as pastilhas
ELEMENTS = {
    "Au": 79, "Pd": 46, "Pt": 78, "Si": 14, "Co": 27, "Fe": 26, "Mn": 25,
}

# k: au (ouro), fe (ferro), mn (manganês), ru (imóvel rural)
# facts: (tipo, ...) formatados por idioma em build.py
#   ("n", valor, casas, unidade)  ("r", a, b, unidade)  ("approx", v, casas, unidade)
#   ("le", v, unidade)  ("frac", a, b)  ("txt", "texto")  ("money_brl", milhões)
ASSETS = [
    {
        "slug": "curionopolis", "num": 1, "k": "au", "tiles": ["Au", "Pd", "Pt", "Si"],
        "state": "PA", "lat": -5.95, "lon": -49.62, "price": {"usd_range": [1000, 3000]},
        "facts": [("n", 628.5, 1, "ha"), ("n", 33.0, 1, "t Au"), ("n", 2.4, 1, "g/t"),
                  ("n", 1.06, 2, "Moz"), ("n", 17.1, 1, "Mt"), ("n", 799, 0, "kg")],
    },
    {
        "slug": "cavalcante", "num": 2, "k": "au", "tiles": ["Au"],
        "state": "GO", "lat": -13.6, "lon": -47.45, "price": {"usd": 3},
        "facts": [("n", 1000, 0, "ha"), ("n", 1.2, 1, "t Au"), ("n", 11.6, 1, "g/t"),
                  ("n", 13.2, 1, "g/t"), ("n", 25, 0, "t/day"), ("money_brl", 7.372)],
    },
    {
        "slug": "trairao", "num": 3, "k": "au", "tiles": ["Au", "Co", "REE"],
        "state": "RR", "lat": 3.6, "lon": -61.45, "price": {"brl": 8},
        "facts": [("approx", 9400, 0, "ha"), ("frac", 26, 58), ("n", 48, 0, "specks"),
                  ("n", 3, 0, ""), ("n", 3623, 0, "ppm"), ("le", 37, "%")],
    },
    {
        "slug": "sofia", "num": 4, "k": "fe", "tiles": ["Fe"],
        "state": "MG", "lat": -20.41, "lon": -44.02, "price": {"usd": 80},
        "facts": [("n", 263.7, 1, "Mt"), ("n", 109.4, 1, "Mt"), ("n", 46.4, 1, "% Fe"),
                  ("n", 67, 0, "% Fe"), ("n", 43, 0, "ha"), ("n", 59, 0, "km")],
    },
    {
        "slug": "magnetita", "num": 5, "k": "fe", "tiles": ["Fe"],
        "state": "MG", "lat": -20.15, "lon": -43.8, "price": {"brl": 60},
        "facts": [("n", 5, 0, "Mt"), ("n", 5.04, 2, "Mt"), ("n", 35000, 0, "t"),
                  ("n", 2, 0, ""), ("n", 12, 0, ""), ("n", 6, 0, "")],
    },
    {
        "slug": "sao-jorge", "num": 6, "k": "fe", "tiles": ["Fe"],
        "state": "MG", "lat": -20.66, "lon": -44.33, "price": None,
        "facts": [("approx", 684, 0, "ha"), ("r", 60, 67, "% Fe"), ("n", 10.4, 1, "Mt"),
                  ("n", 1.5, 1, "Mt"), ("n", 3.6, 1, "Mt"), ("n", 150, 0, "km")],
    },
    {
        "slug": "mina-das-flores", "num": 7, "k": "mn", "tiles": ["Mn"],
        "state": "MG", "lat": -21.03, "lon": -44.32, "price": {"usd": 15},
        "facts": [("n", 307.5, 1, "ha"), ("txt", "1936"), ("yrs", 2005, 2025),
                  ("n", 5, 0, ""), ("n", 5, 0, "points"), ("n", 75, 0, "km")],
    },
    {
        "slug": "queluzito", "num": 8, "k": "mn", "tiles": ["Mn"],
        "state": "MG", "lat": -20.74, "lon": -43.88, "price": {"brl": 3.5},
        "facts": [("n", 1.56, 2, "Mt"), ("n", 7.2, 1, "Mt"), ("approx", 20, 0, "% Mn"),
                  ("n", 50000, 0, "t/yr"), ("n", 46.74, 2, "% Mn"), ("n", 1757.7, 1, "ha")],
    },
    {
        "slug": "fazenda-tres-marias", "num": 9, "k": "ru", "tiles": [],
        "state": "MG", "lat": -18.2, "lon": -45.24, "price": None,
        "facts": [("n", 702.69, 2, "ha"), ("n", 145.2, 1, ""), ("r", 564, 767, "m"),
                  ("n", 15.2, 1, "km"), ("n", 26.7, 1, "km"), ("approx", 8, 0, "km")],
    },
]

STATES = ["MG", "PA", "GO", "RR"]


def usd_from_brl(brl_millions):
    """Dólar estimado, arredondado para cima com 1 casa (em milhões)."""
    return math.ceil(brl_millions / FX * 10 - 1e-9) / 10

# Formulários: script do Google (Apps Script) publicado na conta do Sandoval.
# FORM_ENDPOINT é a URL /exec do app da Web; o código do script sai em apps-script/Code.gs.
FORM_TO = "sandovalcarvalho10@gmail.com"
FORM_CC = "leoimpelizieri@gmail.com"
FORM_ENDPOINT = "https://script.google.com/macros/s/AKfycbyhC8woJn_dhgdVONSdJQI5GfD-Tk-L9-mIa_cj1PfOiiFPogEDmlAoWNAMKF2hL1G-/exec"
