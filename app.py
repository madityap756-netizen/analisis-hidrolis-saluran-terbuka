import base64
import math
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PNG = os.path.join(BASE_DIR, "logo.png")

st.set_page_config(
    page_title="Analisis Hidrolis Saluran Terbuka",
    page_icon=LOGO_PNG if os.path.exists(LOGO_PNG) else "🌊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

G = 9.81
MAX_ITER = 200

# -------------------- PERHITUNGAN HIDROLIS --------------------
def geometri(bentuk, y, b, z, D):
    if bentuk == "Persegi panjang":
        return b * y, b + 2 * y, b
    if bentuk == "Trapesium":
        return y * (b + z * y), b + 2 * y * math.sqrt(1 + z**2), b + 2 * z * y

    theta = 2 * math.acos(1 - 2 * y / D)
    A = D**2 * (theta - math.sin(theta)) / 8
    P = D * theta / 2
    T = 2 * math.sqrt(y * (D - y))
    return A, P, T


def debit(bentuk, y, b, z, D, n, S):
    A, P, _ = geometri(bentuk, y, b, z, D)
    R = A / P
    V = (1 / n) * R ** (2 / 3) * math.sqrt(S)
    return A * V


def cari_y(bentuk, b, z, D, n, S, Q_target, toleransi):
    ya = 0.0

    if bentuk == "Lingkaran parsial":
        yb = 0.938 * D
        if debit(bentuk, yb, b, z, D, n, S) < Q_target:
            return None, []
    else:
        yb = 1.0
        while debit(bentuk, yb, b, z, D, n, S) < Q_target:
            yb *= 2
            if yb > 1e6:
                return None, []

    rows = []
    y = yb
    for i in range(1, MAX_ITER + 1):
        y = (ya + yb) / 2
        Q_calc = debit(bentuk, y, b, z, D, n, S)
        selisih = Q_calc - Q_target
        rows.append({
            "Iterasi": i,
            "ya (m)": ya,
            "yb (m)": yb,
            "y (m)": y,
            "Q hitung (m³/s)": Q_calc,
            "Selisih (m³/s)": selisih,
        })

        if abs(selisih) <= toleransi:
            return y, rows
        if Q_calc < Q_target:
            ya = y
        else:
            yb = y

    return y, rows


def hitung_semua(bentuk, y, b, z, D, n, S):
    A, P, T = geometri(bentuk, y, b, z, D)
    R = A / P
    V = (1 / n) * R ** (2 / 3) * math.sqrt(S)
    Q = A * V
    E = y + V**2 / (2 * G)
    Dh = A / T
    Fr = V / math.sqrt(G * Dh)

    # Ambang 0,005 supaya konsisten dengan tampilan 2 angka desimal (Fr 1,00 = kritis)
    if abs(Fr - 1) < 0.005:
        rezim = "KRITIS"
    elif Fr < 1:
        rezim = "SUBKRITIS"
    else:
        rezim = "SUPERKRITIS"

    return {
        "y": y, "A": A, "P": P, "T": T, "R": R, "V": V,
        "Q": Q, "E": E, "Dh": Dh, "Fr": Fr, "rezim": rezim
    }


# -------------------- FORMAT ANGKA --------------------
def fmt(value, digits=2):
    """Angka hasil perhitungan: 2 angka di belakang koma, format Indonesia (1.234,56)."""
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ft(value):
    """Sama seperti fmt, tetapi aman dipakai di dalam LaTeX (koma desimal tidak diberi spasi)."""
    return fmt(value).replace(",", "{,}")


def fg(value):
    """Nilai masukan (n, S, toleransi) ditampilkan apa adanya agar tidak terbulatkan jadi 0,03."""
    teks = f"{value:.6f}".rstrip("0").rstrip(".")
    return teks.replace(".", ",")


# -------------------- GAMBAR (SVG) --------------------
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" width="80" height="80">'
    '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f86b5"/>'
    '<stop offset="1" stop-color="#0e4d73"/></linearGradient>'
    '<linearGradient id="air" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8adcfc"/>'
    '<stop offset="1" stop-color="#2aa3dc"/></linearGradient></defs>'
    '<rect width="80" height="80" rx="18" fill="url(#bg)"/>'
    '<rect x="1" y="1" width="78" height="78" rx="17" fill="none" stroke="#ffffff" stroke-opacity=".28" stroke-width="1.5"/>'
    '<line x1="14" y1="17" x2="66" y2="17" stroke="#d9f1fb" stroke-width="1.8" stroke-dasharray="3 3.5" stroke-linecap="round"/>'
    '<path d="M17.5 36 Q24 32.5 32 36 T48 36 T62.5 36 L55.5 57.5 L24.5 57.5 Z" fill="url(#air)"/>'
    '<path d="M13 27 L24 60 L56 60 L67 27" fill="none" stroke="#f3b184" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)

WAVE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 120" preserveAspectRatio="none">'
    '<path d="M0,64 C180,16 420,104 700,66 C980,28 1220,96 1440,52 L1440,120 L0,120 Z" fill="#2a78a6" fill-opacity=".45"/>'
    '<path d="M0,78 C200,44 430,104 720,88 C990,72 1210,108 1440,90 L1440,120 L0,120 Z" fill="#edf4f8"/>'
    '</svg>'
)

WALL = "#7a5846"
AIR = "#5fc3f0"


def data_uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def ikon_bentuk(bentuk):
    """Ikon kecil penampang untuk kartu pilihan bentuk."""
    if bentuk == "Persegi panjang":
        isi = (f'<rect x="38.5" y="32" width="43" height="16" fill="{AIR}"/>'
               f'<rect x="36" y="14" width="48" height="36" rx="2" fill="none" stroke="{WALL}" stroke-width="5" stroke-linejoin="round"/>')
    elif bentuk == "Trapesium":
        isi = (f'<polygon points="34,30 86,30 77.5,47.5 42.5,47.5" fill="{AIR}"/>'
               f'<path d="M26 14 L42 50 L78 50 L94 14" fill="none" stroke="{WALL}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    else:
        isi = (f'<path d="M41.67 40 A20 20 0 0 0 78.33 40 Z" fill="{AIR}"/>'
               f'<circle cx="60" cy="32" r="20" fill="none" stroke="{WALL}" stroke-width="5"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 64">{isi}</svg>'


def svg_penampang(bentuk, y, b, z, D):
    """Gambar penampang saluran lengkap dengan muka air dan keterangan kedalaman y."""
    if bentuk == "Persegi panjang":
        H = 1.5 * y
        wall = [(0, H), (0, 0), (b, 0), (b, H)]
        water = [(0, 0), (b, 0), (b, y), (0, y)]
        xl, xr, tertutup = 0.0, b, False
    elif bentuk == "Trapesium":
        H = 1.5 * y
        wall = [(-z * H, H), (0, 0), (b, 0), (b + z * H, H)]
        water = [(0, 0), (b, 0), (b + z * y, y), (-z * y, y)]
        xl, xr, tertutup = -z * y, b + z * y, False
    else:
        r = D / 2
        wall = [
            (r + r * math.sin(a), r - r * math.cos(a))
            for a in [i * 2 * math.pi / 160 for i in range(160)]
        ]
        theta = 2 * math.acos(1 - 2 * y / D)
        water = [
            (r + r * math.sin(-theta / 2 + theta * i / 80),
             r - r * math.cos(-theta / 2 + theta * i / 80))
            for i in range(81)
        ]
        lebar = 2 * math.sqrt(y * (D - y))
        xl, xr, tertutup = r - lebar / 2, r + lebar / 2, True

    xs = [p[0] for p in wall]
    ys = [p[1] for p in wall]
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    W, pad = 360, 30
    s = min((W - 2 * pad) / (xmax - xmin), 240 / (ymax - ymin))
    Ht = max(170, s * (ymax - ymin) + 2 * pad + 20)
    ox = (W - s * (xmax - xmin)) / 2 - s * xmin
    oy = (Ht + s * (ymax - ymin)) / 2 + s * ymin

    def px(x):
        return ox + s * x

    def py(v):
        return oy - s * v

    def titik(daftar):
        return " ".join(f"{px(x):.1f},{py(v):.1f}" for x, v in daftar)

    tag_dinding = "polygon" if tertutup else "polyline"
    cx = px((xl + xr) / 2)
    y_atas, y_bawah = py(y), py(0)
    y_tengah = (y_atas + y_bawah) / 2

    # Label y: di dalam air bila cukup tinggi, jika tidak di atas muka air agar tidak menabrak dinding
    gaya_teks = ('font-family="Arial, Helvetica, sans-serif" font-size="18" font-weight="700" fill="#0b2b40" '
                 'stroke="#ffffff" stroke-width="4" stroke-opacity=".85" paint-order="stroke"')
    if (y_bawah - y_atas) >= 70:
        label = f'<text x="{cx + 10:.1f}" y="{y_tengah + 6:.1f}" {gaya_teks}>y = {fmt(y)} m</text>'
    else:
        label = (f'<text x="{cx:.1f}" y="{y_atas - 12:.1f}" text-anchor="middle" {gaya_teks}>'
                 f'y = {fmt(y)} m</text>')

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Ht:.0f}">'
        '<defs><linearGradient id="air" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#8adcfc"/><stop offset="1" stop-color="#2a8fc6"/></linearGradient></defs>'
        f'<polygon points="{titik(water)}" fill="url(#air)"/>'
        f'<{tag_dinding} points="{titik(wall)}" fill="none" stroke="{WALL}" stroke-width="9" '
        'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<line x1="{px(xl):.1f}" y1="{y_atas:.1f}" x2="{px(xr):.1f}" y2="{y_atas:.1f}" '
        'stroke="#e3f6ff" stroke-width="3" stroke-dasharray="7 5"/>'
        f'<line x1="{cx:.1f}" y1="{y_atas:.1f}" x2="{cx:.1f}" y2="{y_bawah:.1f}" stroke="#f2994a" stroke-width="2.5"/>'
        f'<line x1="{cx - 6:.1f}" y1="{y_atas:.1f}" x2="{cx + 6:.1f}" y2="{y_atas:.1f}" stroke="#f2994a" stroke-width="2.5"/>'
        f'<line x1="{cx - 6:.1f}" y1="{y_bawah:.1f}" x2="{cx + 6:.1f}" y2="{y_bawah:.1f}" stroke="#f2994a" stroke-width="2.5"/>'
        f'{label}'
        '</svg>'
    )
    return svg


# -------------------- HELPER TAMPILAN --------------------
def html(s):
    """Tulis blok HTML (spasi di awal baris dan baris kosong dibuang agar tidak dianggap kode markdown)."""
    st.markdown("\n".join(l.strip() for l in s.splitlines() if l.strip()), unsafe_allow_html=True)


def kartu_seksi(key):
    """Kartu putih bernomor. Memakai key agar bisa digayakan lewat CSS (butuh Streamlit terbaru)."""
    try:
        return st.container(key=key)
    except TypeError:
        return st.container()


def pilih(kunci, nilai):
    st.session_state[kunci] = nilai


def ubin(label, nilai, satuan=""):
    unit = f'<span class="unit">{satuan}</span>' if satuan else ""
    return f'<div class="tile"><div class="lab">{label}</div><div class="val">{nilai}{unit}</div></div>'


REZIM = {
    "SUBKRITIS": ("#1f8a4c", "Aliran subkritis", "Aliran tenang dan dalam, dipengaruhi kondisi hilir."),
    "KRITIS": ("#d98a00", "Aliran kritis", "Kondisi peralihan; energi spesifik minimum untuk debit tersebut."),
    "SUPERKRITIS": ("#c62828", "Aliran superkritis", "Aliran deras dan dangkal, dipengaruhi kondisi hulu."),
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700;800&display=swap');

.stApp {background:#edf4f8;}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], section.main {overflow-x:hidden;}
header[data-testid="stHeader"] {position:absolute; background:transparent;}
footer {visibility:hidden;}
.stApp .block-container, .stApp [data-testid="stMainBlockContainer"] {
  max-width:1180px; padding:0 1rem 4rem;
}

/* ---------- Header ---------- */
.hero {
  position:relative; z-index:1; width:100vw; margin-left:calc(50% - 50vw); color:#fff;
  background:
    radial-gradient(900px 420px at 10% 0%, #0f6a9c 0%, rgba(15,106,156,0) 70%),
    linear-gradient(160deg, #0a4a73 0%, #072f4a 55%, #06283d 100%);
  padding:3.6rem 0 8.4rem;
}
.hero::after {
  content:""; position:absolute; left:0; right:0; bottom:-1px; height:120px;
  background:url("__WAVE__") center bottom / 100% 100% no-repeat;
}
.hero-in {max-width:1180px; margin:0 auto; padding:0 1rem; position:relative; z-index:2;}
.hero .logo {width:80px; height:80px; border-radius:18px; display:block; margin-bottom:1.1rem;
  box-shadow:0 10px 24px rgba(0,0,0,.3);}
.hero h1 {
  font-family:'Outfit', sans-serif; font-weight:800; font-size:clamp(2rem, 4.6vw, 3.6rem);
  line-height:1.08; letter-spacing:-.02em; color:#fff; margin:0; padding:0; max-width:980px;
}
.hero p {color:#dcecf5; font-size:1.12rem; line-height:1.6; max-width:610px; margin:1.2rem 0 0;}

/* ---------- Kartu bernomor ---------- */
.stApp [class*="st-key-sec_"] {
  position:relative; background:#fff; border:1px solid #e3edf3; border-radius:24px;
  padding:1.5rem 1.7rem 1.7rem; margin-left:74px; width:calc(100% - 74px); box-sizing:border-box;
  box-shadow:0 12px 32px rgba(8,47,73,.07);
}
.stApp .st-key-sec_panduan {margin-top:-4.6rem; z-index:3;}
.stApp [class*="st-key-sec_"]::before {
  position:absolute; left:-72px; top:0; width:54px; height:54px; border-radius:50%;
  background:#1478b4; color:#fff; font-family:'Outfit', sans-serif; font-weight:700; font-size:1.5rem;
  display:flex; align-items:center; justify-content:center; box-shadow:0 6px 14px rgba(20,120,180,.35);
}
.stApp .st-key-sec_panduan::before {content:"1";}
.stApp .st-key-sec_data::before {content:"2";}
.stApp .st-key-sec_hasil::before {content:"3";}
.stApp .st-key-sec_rincian::before {content:"4";}
.stApp [class*="st-key-sec_"]::after {
  content:""; position:absolute; left:-46px; top:62px; width:2px; height:110px;
  max-height:calc(100% - 80px); background:#c3d7e3; border-radius:2px;
}
.card-title {font-family:'Outfit', sans-serif; font-weight:700; font-size:1.55rem; color:#0b2b40; margin:0;}
.sub-label {font-weight:700; color:#0b2b40; margin:.2rem 0 0;}

/* ---------- Panduan ---------- */
.gsteps {display:grid; grid-template-columns:repeat(4,1fr); gap:14px;}
.gstep {background:#e9f2f7; border-radius:16px; padding:16px 18px;}
.gstep h4 {font-family:'Outfit', sans-serif; font-size:1.08rem; margin:0 0 .35rem; padding:0; color:#0b2b40;}
.gstep p {margin:0; color:#5d7284; line-height:1.6; font-size:.95rem;}
.gtable {width:100%; border-collapse:separate; border-spacing:0; background:#fff;
  border:1px solid #d3e2ea; border-radius:14px; overflow:hidden; font-size:.87rem;}
.gtable th {background:#1478b4; color:#fff; text-align:left; padding:10px 12px; font-weight:600;}
.gtable td {padding:9px 12px; color:#27425a; border-top:1px solid #e3edf3; vertical-align:top;}
.gtable tr:nth-child(even) td {background:#f5fafc;}
.gtable td:first-child {font-weight:700; color:#1478b4; white-space:nowrap;}
.tips {background:#fff8e1; border:1px solid #f3dc9a; border-left:6px solid #f2b705;
  border-radius:14px; padding:14px 18px; margin-top:14px; color:#5b4a10; font-size:.9rem; line-height:1.65;}

/* ---------- Pilihan kartu ---------- */
.opt {background:#fff; border:2px solid #d9e6ee; border-radius:18px; padding:14px 16px; text-align:center;}
.opt.sel {background:#e6f1f7; border-color:#1478b4;}
.opt.left {text-align:left;}
.opt-ico {height:64px; display:block; margin:0 auto 6px;}
.opt-t {font-family:'Outfit', sans-serif; font-weight:700; font-size:1.08rem; color:#0b2b40;}
.opt-s {color:#5d7284; font-size:.92rem; margin-top:2px;}
.chips-n span {display:inline-block; background:#e4eef4; border:1px solid #d3e2ea; color:#3d566a;
  border-radius:999px; padding:.1rem .65rem; font-size:.8rem; margin:0 .35rem .3rem 0;}

.stApp [data-testid="stWidgetLabel"] p {font-weight:700; color:#0b2b40;}
.stApp div[data-baseweb="input"], .stApp div[data-baseweb="base-input"] {
  background:#eef4f8 !important; border-radius:14px !important;
}
.stApp div[data-baseweb="input"] {border:1px solid #d3e2ea !important;}
.stApp .stButton > button {border-radius:12px; font-weight:600;}
.stApp div[data-testid="stExpander"] {border-radius:14px; background:#f7fbfd;}
.stApp button[data-baseweb="tab"] {font-weight:600;}

/* ---------- Hasil ---------- */
.res-main {font-family:'Outfit', sans-serif; color:#0b2b40; line-height:1; display:flex;
  align-items:baseline; gap:.55rem; flex-wrap:wrap;}
.res-sym {font-size:3.3rem; font-weight:600;}
.res-val {font-size:4.3rem; font-weight:700;}
.res-unit {font-size:1.3rem; color:#5d7284; font-weight:500;}
.badge {display:block; width:fit-content; color:#fff; font-weight:700; border-radius:999px; padding:.38rem 1.05rem; margin:1.1rem 0 .7rem;}
.res-desc {color:#2b4458; font-size:1.08rem; margin:0;}
.meter {position:relative; height:14px; border-radius:999px; margin:26px 0 8px;
  background:linear-gradient(90deg, #1f8a4c 0%, #1f8a4c 49.5%, #e8a13a 49.5%, #e8a13a 50.5%, #c62828 50.5%, #c62828 100%);}
.meter .mark {position:absolute; top:-6px; width:5px; height:26px; border-radius:3px; background:#0b2b40; transform:translateX(-50%);}
.meter-lab {position:relative; height:18px; font-size:.82rem; color:#5d7284;}
.meter-lab span {position:absolute; top:0;}
.draw {width:100%; max-width:390px; display:block; margin:0 auto;}
.tiles {display:grid; grid-template-columns:repeat(6,1fr); gap:12px; margin-top:.4rem;}
.tile {background:#e9f2f7; border-radius:14px; padding:14px 16px;}
.tile .lab {color:#5d7284; font-size:.82rem;}
.tile .val {font-family:'Outfit', sans-serif; font-weight:700; font-size:1.4rem; color:#0b2b40; margin-top:.2rem;}
.tile .unit {font-size:.85rem; font-weight:500; color:#5d7284; margin-left:.3rem;}

.foot {text-align:center; color:#5d7284; font-size:.85rem; padding:1.2rem 0 .4rem;}

@media (max-width: 1000px) {
  .gsteps {grid-template-columns:repeat(2,1fr);}
  .tiles {grid-template-columns:repeat(3,1fr);}
}
@media (max-width: 760px) {
  .stApp [class*="st-key-sec_"] {margin-left:0; width:100%;}
  .stApp [class*="st-key-sec_"]::before, .stApp [class*="st-key-sec_"]::after {display:none;}
  .gsteps {grid-template-columns:1fr;}
  .tiles {grid-template-columns:repeat(2,1fr);}
  .res-val {font-size:3.2rem;}
}
</style>
""".replace("__WAVE__", data_uri(WAVE_SVG))

html(CSS + f"""
<div class="hero"><div class="hero-in">
  <img class="logo" src="{data_uri(LOGO_SVG)}" alt="Logo">
  <h1>Analisis Hidrolis Saluran Terbuka dengan Variasi Penampang</h1>
  <p>Hitung debit, kecepatan, energi spesifik, bilangan Froude, dan kedalaman normal
  untuk saluran persegi panjang, trapesium, dan lingkaran parsial dengan rumus Manning.</p>
</div></div>
""")

# -------------------- 1. PANDUAN --------------------
with kartu_seksi("sec_panduan"):
    html('<div class="card-title">Panduan penggunaan</div>')
    html("""
    <div class="gsteps">
      <div class="gstep"><h4>Pilih bentuk dan analisis</h4>
        <p>Tentukan bentuk penampang, lalu pilih apakah y atau Q yang sudah Anda ketahui.</p></div>
      <div class="gstep"><h4>Isi data saluran</h4>
        <p>Masukkan dimensi, koefisien Manning (n), dan kemiringan dasar (S). Gunakan titik sebagai pemisah desimal.</p></div>
      <div class="gstep"><h4>Isi y atau Q</h4>
        <p>Untuk Q diketahui, tambahkan toleransi. Program mencari y dengan Trial and Error.</p></div>
      <div class="gstep"><h4>Baca hasilnya</h4>
        <p>Hasil berubah otomatis setiap kali angka diubah. Satuan memakai meter dan detik.</p></div>
    </div>
    """)
    with st.expander("📖 Penjelasan simbol, contoh isian, dan tips"):
        html("""
        <table class="gtable">
          <tr><th>Simbol</th><th>Arti</th><th>Satuan</th><th>Contoh</th><th>Keterangan</th></tr>
          <tr><td>b</td><td>Lebar dasar saluran</td><td>m</td><td>4,00</td><td>Persegi panjang dan trapesium</td></tr>
          <tr><td>z</td><td>Kemiringan sisi (horizontal : vertikal)</td><td>–</td><td>1,50</td><td>Trapesium saja. z = jarak horizontal untuk tiap 1 m naik vertikal</td></tr>
          <tr><td>D</td><td>Diameter saluran</td><td>m</td><td>1,50</td><td>Lingkaran parsial; kedalaman y harus lebih kecil dari D</td></tr>
          <tr><td>n</td><td>Koefisien kekasaran Manning</td><td>–</td><td>0,025</td><td>Beton halus 0,013; pasangan batu 0,025; tanah berumput 0,030</td></tr>
          <tr><td>S</td><td>Kemiringan dasar saluran</td><td>m/m</td><td>0,0015</td><td>0,0015 berarti turun 1,5 m tiap 1.000 m</td></tr>
          <tr><td>y</td><td>Kedalaman aliran</td><td>m</td><td>1,20</td><td>Dipakai pada mode &quot;Kedalaman y diketahui&quot;</td></tr>
          <tr><td>Q</td><td>Debit aliran</td><td>m³/s</td><td>9,57</td><td>Dipakai pada mode &quot;Debit Q diketahui&quot;</td></tr>
          <tr><td>Toleransi</td><td>Batas selisih debit pada trial and error</td><td>m³/s</td><td>0,001</td><td>Iterasi berhenti saat selisih Q hitung dan Q diketahui sudah di bawah nilai ini</td></tr>
        </table>
        <div class="tips">
          <b>💡 Tips pengisian</b><br>
          • Gunakan satuan meter dan detik untuk semua isian.<br>
          • Ketik angka desimal dengan tanda titik, misalnya <b>0.025</b>. Hasil ditampilkan dengan koma dan 2 angka di belakang koma.<br>
          • Pesan merah muncul bila data tidak valid, misalnya y ≥ D pada lingkaran parsial, atau debit melebihi kapasitas penampang.<br>
          • Perhitungan mengasumsikan aliran permanen seragam (persamaan Manning).
        </div>
        """)

# -------------------- 2. MASUKKAN DATA --------------------
st.session_state.setdefault("bentuk", "Trapesium")
st.session_state.setdefault("mode", "Kedalaman y diketahui")

BENTUK = ["Persegi panjang", "Trapesium", "Lingkaran parsial"]
MODE = [
    ("Kedalaman y diketahui", "Hitung debit Q dan parameter lain"),
    ("Debit Q diketahui", "Cari kedalaman normal y (Trial and Error)"),
]

with kartu_seksi("sec_data"):
    html('<div class="card-title">Masukkan data</div>')

    html('<div class="sub-label">Bentuk penampang</div>')
    kol = st.columns(3)
    for i, nama in enumerate(BENTUK):
        terpilih = st.session_state.bentuk == nama
        with kol[i]:
            html(
                f'<div class="opt{" sel" if terpilih else ""}">'
                f'<img class="opt-ico" src="{data_uri(ikon_bentuk(nama))}" alt="">'
                f'<div class="opt-t">{nama}</div></div>'
            )
            st.button("✓ Dipilih" if terpilih else "Pilih", key=f"btn_bentuk_{i}",
                      use_container_width=True, type="primary" if terpilih else "secondary",
                      on_click=pilih, args=("bentuk", nama))

    html('<div class="sub-label">Jenis analisis</div>')
    kol = st.columns(2)
    for i, (nama, ket) in enumerate(MODE):
        terpilih = st.session_state.mode == nama
        with kol[i]:
            html(
                f'<div class="opt left{" sel" if terpilih else ""}">'
                f'<div class="opt-t">{nama}</div><div class="opt-s">{ket}</div></div>'
            )
            st.button("✓ Dipilih" if terpilih else "Pilih", key=f"btn_mode_{i}",
                      use_container_width=True, type="primary" if terpilih else "secondary",
                      on_click=pilih, args=("mode", nama))

    bentuk = st.session_state.bentuk
    mode = st.session_state.mode

    # Daftar isian sesuai pilihan
    isian = []
    if bentuk == "Lingkaran parsial":
        isian.append(("D", "Diameter D (m)", dict(
            min_value=0.01, value=1.5, step=0.1, format="%.3f",
            help="Diameter dalam saluran lingkaran, dalam meter.")))
    else:
        isian.append(("b", "Lebar dasar b (m)", dict(
            min_value=0.01, value=4.0, step=0.1, format="%.3f",
            help="Lebar dasar saluran, dalam meter.")))
        if bentuk == "Trapesium":
            isian.append(("z", "Kemiringan sisi z (H : V)", dict(
                min_value=0.0, value=1.5, step=0.1, format="%.3f",
                help="z = jarak horizontal untuk setiap 1 m naik vertikal. z = 0 berarti dinding tegak.")))
    isian.append(("n", "Koefisien Manning n", dict(
        min_value=0.001, value=0.025, step=0.001, format="%.4f",
        help="Koefisien kekasaran dinding saluran. Lihat tabel nilai umum di bawah.")))
    isian.append(("S", "Kemiringan dasar S (m/m)", dict(
        min_value=0.00001, value=0.0015, step=0.0001, format="%.5f",
        help="Beda tinggi dasar saluran dibagi panjang saluran.")))
    if mode == "Kedalaman y diketahui":
        isian.append(("y", "Kedalaman aliran y (m)", dict(
            min_value=0.001, value=1.2, step=0.1, format="%.4f",
            help="Kedalaman air di dalam saluran, dalam meter.")))
    else:
        isian.append(("Q", "Debit diketahui Q (m³/s)", dict(
            min_value=0.0001, value=9.568, step=0.5, format="%.4f",
            help="Debit yang ingin dilewatkan saluran.")))
        isian.append(("tol", "Toleransi (m³/s)", dict(
            min_value=0.000001, value=0.001, step=0.0005, format="%.6f",
            help="Semakin kecil, semakin teliti, tetapi iterasi semakin banyak.")))

    nilai = {}
    for awal in range(0, len(isian), 4):
        kol = st.columns(4)
        for kolom, (kunci, label, opsi) in zip(kol, isian[awal:awal + 4]):
            with kolom:
                nilai[kunci] = st.number_input(label, key=f"in_{kunci}", **opsi)
                if kunci == "n":
                    html('<div class="chips-n"><span>beton halus 0,013</span><span>tanah 0,025</span>'
                         '<span>berumput 0,035</span></div>')

    with st.expander("📋 Nilai Manning yang umum"):
        st.dataframe(pd.DataFrame({
            "Material": ["Beton halus", "Beton biasa", "Pasangan batu", "Tanah lurus bersih", "Tanah berumput", "Pipa PVC/plastik"],
            "n": [0.013, 0.015, 0.025, 0.022, 0.030, 0.011],
        }), hide_index=True, use_container_width=True)

b = nilai.get("b", 0.0)
z = nilai.get("z", 0.0)
D = nilai.get("D", 1.5)
n = nilai["n"]
S = nilai["S"]

# -------------------- HITUNG HASIL --------------------
galat = None
iterasi = []
if mode == "Kedalaman y diketahui":
    y_hasil = nilai["y"]
    if bentuk == "Lingkaran parsial" and y_hasil >= D:
        galat = "Untuk lingkaran parsial, kedalaman y harus lebih kecil dari diameter D."
else:
    Q_input = nilai["Q"]
    toleransi = nilai["tol"]
    y_hasil, iterasi = cari_y(bentuk, b, z, D, n, S, Q_input, toleransi)
    if y_hasil is None:
        galat = "Debit melebihi kapasitas maksimum penampang lingkaran parsial. Perbesar diameter atau kemiringan, atau kurangi debit."


def tampil_teori():
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Persamaan kontinuitas**")
        st.latex(r"Q=A\cdot V")
        st.markdown("**Persamaan Manning**")
        st.latex(r"V=\frac{1}{n}R^{2/3}S^{1/2},\qquad R=\frac{A}{P}")
    with c2:
        st.markdown("**Energi spesifik**")
        st.latex(r"E=y+\frac{V^2}{2g}")
        st.markdown("**Bilangan Froude**")
        st.latex(r"D_h=\frac{A}{T},\qquad Fr=\frac{V}{\sqrt{gD_h}}")

    st.markdown("**Rumus geometri penampang**")
    g1, g2, g3 = st.columns(3)
    with g1:
        st.markdown("**Persegi panjang**")
        st.latex(r"A=b\cdot y")
        st.latex(r"P=b+2y")
        st.latex(r"T=b")
    with g2:
        st.markdown("**Trapesium**")
        st.latex(r"A=y(b+zy)")
        st.latex(r"P=b+2y\sqrt{1+z^2}")
        st.latex(r"T=b+2zy")
    with g3:
        st.markdown("**Lingkaran parsial**")
        st.latex(r"\theta=2\cos^{-1}\!\left(1-\frac{2y}{D}\right)")
        st.latex(r"A=\frac{D^2(\theta-\sin\theta)}{8},\quad P=\frac{D\theta}{2}")
        st.latex(r"T=2\sqrt{y(D-y)}")

    st.markdown("**Klasifikasi rezim aliran**")
    st.write("- Fr < 1: subkritis — relatif tenang.")
    st.write("- Fr ≈ 1: kritis — kondisi peralihan.")
    st.write("- Fr > 1: superkritis — relatif deras.")


# -------------------- 3. HASIL --------------------
with kartu_seksi("sec_hasil"):
    if galat:
        st.error(galat)
    else:
        h = hitung_semua(bentuk, y_hasil, b, z, D, n, S)
        warna, nama_rezim, deskripsi = REZIM[h["rezim"]]
        if mode == "Kedalaman y diketahui":
            simbol, utama, satuan_utama = "Q", fmt(h["Q"]), "m³/s"
        else:
            simbol, utama, satuan_utama = "y", fmt(h["y"]), "m"
        posisi = min(h["Fr"] / 2, 1) * 100

        kiri, kanan = st.columns([1.1, 1], vertical_alignment="center")
        with kiri:
            html(f"""
            <div class="res-main"><span class="res-sym">{simbol} =</span><span class="res-val">{utama}</span><span class="res-unit">{satuan_utama}</span></div>
            <div class="badge" style="background:{warna}">{nama_rezim}</div>
            <p class="res-desc">{deskripsi}</p>
            <div class="meter"><div class="mark" style="left:{posisi:.1f}%"></div></div>
            <div class="meter-lab"><span style="left:0">0</span><span style="left:50%;transform:translateX(-50%)">Fr = 1</span><span style="right:0">2 atau lebih</span></div>
            """)
        with kanan:
            html(f'<img class="draw" src="{data_uri(svg_penampang(bentuk, h["y"], b, z, D))}" alt="Penampang saluran">')

        daftar = [
            ("Luas basah A", fmt(h["A"]), "m²"),
            ("Keliling basah P", fmt(h["P"]), "m"),
            ("Jari-jari hidrolis R", fmt(h["R"]), "m"),
            ("Lebar puncak T", fmt(h["T"]), "m"),
            ("Kecepatan V", fmt(h["V"]), "m/s"),
            ("Debit Q", fmt(h["Q"]), "m³/s"),
            ("Energi spesifik E", fmt(h["E"]), "m"),
            ("Kedalaman hidrolis Dh", fmt(h["Dh"]), "m"),
            ("Bilangan Froude", fmt(h["Fr"]), ""),
        ]
        html('<div class="tiles">' + "".join(ubin(*item) for item in daftar) + "</div>")

# -------------------- 4. RINCIAN --------------------
with kartu_seksi("sec_rincian"):
    html('<div class="card-title">Rincian perhitungan</div>')
    label_tab = []
    if not galat:
        label_tab.append("🧮 Langkah perhitungan")
        if mode == "Debit Q diketahui" and iterasi:
            label_tab.append("🔁 Trial and error")
        label_tab.append("📈 Kurva debit–kedalaman")
    label_tab.append("📐 Teori dan rumus")
    tab = st.tabs(label_tab)
    i_tab = 0

    if not galat:
        with tab[i_tab]:
            st.caption("Semua hasil dibulatkan menjadi 2 angka di belakang koma.")
            y_, A_, P_, T_ = h["y"], h["A"], h["P"], h["T"]
            if bentuk == "Persegi panjang":
                st.latex(rf"A = b \times y = {ft(b)} \times {ft(y_)} = {ft(A_)}\ \mathrm{{m^2}}")
                st.latex(rf"P = b + 2y = {ft(b)} + 2({ft(y_)}) = {ft(P_)}\ \mathrm{{m}}")
                st.latex(rf"T = b = {ft(T_)}\ \mathrm{{m}}")
            elif bentuk == "Trapesium":
                st.latex(rf"A = y(b+zy) = {ft(y_)}({ft(b)}+{ft(z)}\times{ft(y_)}) = {ft(A_)}\ \mathrm{{m^2}}")
                st.latex(rf"P = b+2y\sqrt{{1+z^2}} = {ft(b)}+2({ft(y_)})\sqrt{{1+{ft(z)}^2}} = {ft(P_)}\ \mathrm{{m}}")
                st.latex(rf"T = b+2zy = {ft(b)}+2({ft(z)})({ft(y_)}) = {ft(T_)}\ \mathrm{{m}}")
            else:
                theta = 2 * math.acos(1 - 2 * y_ / D)
                st.latex(rf"\theta = 2\cos^{{-1}}\left(1-\frac{{2y}}{{D}}\right) = 2\cos^{{-1}}\left(1-\frac{{2({ft(y_)})}}{{{ft(D)}}}\right) = {ft(theta)}\ \mathrm{{rad}}")
                st.latex(rf"A = \frac{{D^2(\theta-\sin\theta)}}{{8}} = \frac{{({ft(D)})^2({ft(theta)}-\sin {ft(theta)})}}{{8}} = {ft(A_)}\ \mathrm{{m^2}}")
                st.latex(rf"P = \frac{{D\theta}}{{2}} = \frac{{({ft(D)})({ft(theta)})}}{{2}} = {ft(P_)}\ \mathrm{{m}}")
                st.latex(rf"T = 2\sqrt{{y(D-y)}} = 2\sqrt{{{ft(y_)}({ft(D)}-{ft(y_)})}} = {ft(T_)}\ \mathrm{{m}}")

            n_tex = fg(n).replace(",", "{,}")
            S_tex = fg(S).replace(",", "{,}")
            st.latex(rf"R = \frac{{A}}{{P}} = \frac{{{ft(A_)}}}{{{ft(P_)}}} = {ft(h['R'])}\ \mathrm{{m}}")
            st.latex(rf"V = \frac{{1}}{{n}}R^{{2/3}}S^{{1/2}} = \frac{{1}}{{{n_tex}}}({ft(h['R'])})^{{2/3}}({S_tex})^{{1/2}} = {ft(h['V'])}\ \mathrm{{m/s}}")
            st.latex(rf"Q = A\times V = {ft(A_)}\times{ft(h['V'])} = {ft(h['Q'])}\ \mathrm{{m^3/s}}")
            st.latex(rf"E = y+\frac{{V^2}}{{2g}} = {ft(y_)}+\frac{{({ft(h['V'])})^2}}{{2(9{{,}}81)}} = {ft(h['E'])}\ \mathrm{{m}}")
            st.latex(rf"D_h = \frac{{A}}{{T}} = \frac{{{ft(A_)}}}{{{ft(T_)}}} = {ft(h['Dh'])}\ \mathrm{{m}}")
            st.latex(rf"Fr = \frac{{V}}{{\sqrt{{gD_h}}}} = \frac{{{ft(h['V'])}}}{{\sqrt{{9{{,}}81\times{ft(h['Dh'])}}}}} = {ft(h['Fr'])}")

        if mode == "Debit Q diketahui" and iterasi:
            i_tab += 1
            with tab[i_tab]:
                st.markdown("**Proses Trial and Error (metode bagi dua)**")
                st.caption(
                    "Jika Q hitung lebih kecil dari Q diketahui, batas bawah dinaikkan. "
                    "Jika lebih besar, batas atas diturunkan. "
                    f"Proses berhenti saat selisih sudah masuk toleransi ({fg(toleransi)} m³/s)."
                )
                df = pd.DataFrame(iterasi)
                if abs(iterasi[-1]["Selisih (m³/s)"]) <= toleransi:
                    st.success(f"Konvergen pada iterasi ke-{len(iterasi)}: y = {fmt(h['y'])} m.")
                st.dataframe(
                    df.style.format({
                        "ya (m)": "{:.2f}", "yb (m)": "{:.2f}", "y (m)": "{:.2f}",
                        "Q hitung (m³/s)": "{:.2f}", "Selisih (m³/s)": "{:+.2f}",
                    }),
                    use_container_width=True,
                    hide_index=True,
                    height=350,
                )
                chart = go.Figure()
                chart.add_trace(go.Scatter(
                    x=df["Iterasi"], y=df["Q hitung (m³/s)"],
                    mode="lines+markers", name="Q hitung",
                    line=dict(color="#1478b4", width=3), marker=dict(size=7),
                ))
                chart.add_hline(y=Q_input, line_dash="dash", line_color="#c62828",
                                annotation_text="Q diketahui")
                chart.update_layout(
                    height=320, xaxis_title="Iterasi", yaxis_title="Debit (m³/s)",
                    margin=dict(l=10, r=10, t=30, b=10),
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    yaxis=dict(gridcolor="rgba(20,120,180,0.12)"),
                    xaxis_gridcolor="rgba(20,120,180,0.12)",
                )
                st.plotly_chart(chart, use_container_width=True)
                if len(iterasi) == MAX_ITER and abs(iterasi[-1]["Selisih (m³/s)"]) > toleransi:
                    st.warning("Batas 200 iterasi tercapai sebelum toleransi terpenuhi.")

        i_tab += 1
        with tab[i_tab]:
            ymax = 0.99 * D if bentuk == "Lingkaran parsial" else max(2 * h["y"], 0.5)
            depths = [ymax * i / 100 for i in range(1, 101)]
            flows = [debit(bentuk, yy, b, z, D, n, S) for yy in depths]
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=flows, y=depths, mode="lines", name="Kurva Q(y)",
                line=dict(color="#1478b4", width=3),
            ))
            fig.add_trace(go.Scatter(
                x=[h["Q"]], y=[h["y"]], mode="markers",
                marker=dict(size=13, color="#c62828", line=dict(color="#fff", width=2)), name="Hasil"
            ))
            fig.update_layout(
                height=340, xaxis_title="Debit Q (m³/s)",
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="Debit Q (m³/s)", gridcolor="rgba(20,120,180,0.12)"),
                yaxis=dict(title="Kedalaman y (m)", gridcolor="rgba(20,120,180,0.12)"),
            )
            st.plotly_chart(fig, use_container_width=True)
        i_tab += 1

    with tab[i_tab]:
        tampil_teori()

html('<div class="foot">Laporan Algoritma Pemrograman Komputer · Teknik Sipil · Universitas Brawijaya · Aliran permanen seragam (Manning)</div>')
