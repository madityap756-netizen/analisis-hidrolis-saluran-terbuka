import math
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Analisis Hidrolis Saluran Terbuka",
    page_icon="🌊",
    layout="wide",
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


def gambar_penampang(bentuk, y, b, z, D):
    fig = go.Figure()

    if bentuk == "Persegi panjang":
        H = 1.5 * y
        wall = [(0, H), (0, 0), (b, 0), (b, H)]
        water = [(0, 0), (b, 0), (b, y), (0, y)]
        x_range = (-0.1 * b, 1.1 * b)
    elif bentuk == "Trapesium":
        H = 1.5 * y
        wall = [(-z * H, H), (0, 0), (b, 0), (b + z * H, H)]
        water = [(0, 0), (b, 0), (b + z * y, y), (-z * y, y)]
        x_range = (-z * H - 0.1 * b, b + z * H + 0.1 * b)
    else:
        r = D / 2
        wall = [
            (r + r * math.sin(a), r - r * math.cos(a))
            for a in [i * 2 * math.pi / 160 for i in range(161)]
        ]
        theta = 2 * math.acos(1 - 2 * y / D)
        water = [
            (r + r * math.sin(-theta / 2 + theta * i / 80),
             r - r * math.cos(-theta / 2 + theta * i / 80))
            for i in range(81)
        ]
        x_range = (-0.1 * D, 1.1 * D)

    fig.add_trace(go.Scatter(
        x=[p[0] for p in water], y=[p[1] for p in water],
        fill="toself", fillcolor="rgba(34,184,207,0.45)",
        line=dict(color="#0f7fb8", width=2), name="Air",
        hoverinfo="skip"
    ))
    fig.add_trace(go.Scatter(
        x=[p[0] for p in wall], y=[p[1] for p in wall],
        mode="lines", line=dict(color="#8b654f", width=6),
        name="Dinding saluran", hoverinfo="skip"
    ))
    fig.add_hline(
        y=y, line_dash="dot", line_color="#0f7fb8", opacity=0.7,
        annotation_text=f"y = {fmt(y)} m", annotation_position="top right",
        annotation_font_color="#0f7fb8", annotation_font_size=13,
    )
    fig.update_layout(
        height=340, margin=dict(l=15, r=15, t=15, b=15),
        xaxis=dict(title="Lebar (m)", range=x_range, scaleanchor="y",
                   gridcolor="rgba(15,127,184,0.10)", zeroline=False),
        yaxis=dict(title="Tinggi (m)", gridcolor="rgba(15,127,184,0.10)", zeroline=False),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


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


def html(s):
    """Tulis blok HTML (spasi di awal baris dan baris kosong dibuang agar tidak dianggap kode markdown)."""
    st.markdown("\n".join(l.strip() for l in s.splitlines() if l.strip()), unsafe_allow_html=True)


def judul(teks):
    html(f'<div class="sec-title"><span class="bar"></span>{teks}</div>')


def kartu(label, nilai, satuan, ikon, warna):
    return (
        f'<div class="pcard" style="border-left-color:{warna}">'
        f'<span class="ico">{ikon}</span>'
        f'<div class="lab">{label}</div>'
        f'<div class="val">{nilai}<span class="unit" style="color:{warna}">{satuan}</span></div>'
        f'</div>'
    )


REZIM = {
    "SUBKRITIS": ("Fr < 1", "linear-gradient(135deg,#0b8f6a,#2fbf8f)",
                  "Aliran relatif tenang, kedalaman cenderung besar, dan dipengaruhi kondisi hilir."),
    "KRITIS": ("Fr ≈ 1", "linear-gradient(135deg,#d98a00,#f2b705)",
               "Kondisi peralihan; energi spesifik minimum untuk debit tersebut."),
    "SUPERKRITIS": ("Fr > 1", "linear-gradient(135deg,#c62828,#ef5350)",
                    "Aliran relatif deras, kedalaman cenderung kecil, dan dipengaruhi kondisi hulu."),
}

# -------------------- TAMPILAN (CSS) --------------------
html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
html, body, .stApp {font-family: 'Poppins', 'Segoe UI', sans-serif;}
.stApp {background: linear-gradient(180deg, #e6f2f8 0%, #f4f9fb 45%, #eaf3f7 100%);}
.block-container {max-width: 1180px; padding-top: 1.6rem;}

section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #ffffff 0%, #e8f3f9 100%);
  border-right: 1px solid #d3e2ea;
}
.side-head {
  background: linear-gradient(135deg, #06283d, #0f7fb8); color: #fff;
  padding: 14px 16px; border-radius: 14px; font-weight: 700; font-size: 1.05rem;
  margin-bottom: 14px; box-shadow: 0 6px 16px rgba(6,40,61,.18);
}
.side-head small {display:block; font-weight:400; font-size:.78rem; opacity:.85; margin-top:2px;}
.side-sec {
  color:#0f7fb8; font-weight:700; font-size:.8rem; letter-spacing:.06em;
  text-transform:uppercase; margin:.4rem 0 .2rem;
}

.hero {
  position: relative; overflow: hidden; color: #fff;
  background: linear-gradient(135deg, #06283d 0%, #0d5a86 55%, #1190c4 100%);
  padding: 2.2rem 2.2rem 1.9rem; border-radius: 22px; margin-bottom: 1.2rem;
  box-shadow: 0 14px 34px rgba(6,40,61,.22);
}
.hero::before {content:""; position:absolute; right:-60px; top:-80px; width:280px; height:280px;
  border-radius:50%; background:rgba(255,255,255,.07);}
.hero::after {content:""; position:absolute; right:110px; bottom:-120px; width:240px; height:240px;
  border-radius:50%; background:rgba(255,255,255,.05);}
.hero h1 {color:#fff; font-size:2rem; font-weight:700; margin:0; padding:0; position:relative; z-index:1;}
.hero p {color:#d6ebf5; margin:.7rem 0 0; max-width:760px; line-height:1.6; position:relative; z-index:1;}
.chips {position:relative; z-index:1;}
.chips span {
  display:inline-block; background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.28);
  padding:.25rem .8rem; border-radius:999px; font-size:.8rem; margin:1rem .45rem 0 0;
}

.sec-title {
  display:flex; align-items:center; gap:.6rem; font-size:1.25rem; font-weight:700;
  color:#06283d; margin:1.5rem 0 .8rem;
}
.sec-title .bar {width:6px; height:1.4rem; border-radius:4px; background:linear-gradient(#22b8cf,#0f7fb8);}

.steps {display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin-bottom:14px;}
.step {
  background:#fff; border:1px solid #d3e2ea; border-radius:16px; padding:16px 18px;
  box-shadow:0 4px 14px rgba(15,127,184,.07);
}
.step .no {
  width:34px; height:34px; border-radius:50%; color:#fff; font-weight:700;
  background:linear-gradient(135deg,#0f7fb8,#22b8cf);
  display:flex; align-items:center; justify-content:center; margin-bottom:.6rem;
}
.step h4 {margin:0 0 .3rem; padding:0; font-size:1rem; color:#06283d;}
.step p {margin:0; color:#4a6072; font-size:.87rem; line-height:1.55;}

.gtable {width:100%; border-collapse:separate; border-spacing:0; background:#fff;
  border:1px solid #d3e2ea; border-radius:14px; overflow:hidden; font-size:.87rem;}
.gtable th {background:#0f7fb8; color:#fff; text-align:left; padding:10px 12px; font-weight:600;}
.gtable td {padding:9px 12px; color:#27425a; border-top:1px solid #e3edf3; vertical-align:top;}
.gtable tr:nth-child(even) td {background:#f5fafc;}
.gtable td:first-child {font-weight:700; color:#0f7fb8; white-space:nowrap;}

.tips {
  background:#fff8e1; border:1px solid #f3dc9a; border-left:6px solid #f2b705;
  border-radius:14px; padding:14px 18px; margin-top:14px; color:#5b4a10; font-size:.87rem; line-height:1.65;
}
.tips b {color:#3f3200;}

.pgrid {display:grid; grid-template-columns:repeat(4,1fr); gap:14px;}
.pgrid2 {display:grid; grid-template-columns:repeat(2,1fr); gap:14px;}
.pcard {
  background:#fff; border:1px solid #d3e2ea; border-left:5px solid #0f7fb8; border-radius:14px;
  padding:14px 16px; box-shadow:0 4px 14px rgba(6,40,61,.06); transition:transform .15s, box-shadow .15s;
}
.pcard:hover {transform:translateY(-3px); box-shadow:0 10px 22px rgba(6,40,61,.12);}
.pcard .ico {float:right; font-size:1.3rem;}
.pcard .lab {color:#5a6f82; font-size:.8rem; font-weight:500;}
.pcard .val {color:#06283d; font-size:1.5rem; font-weight:700; line-height:1.25; margin-top:.25rem;}
.pcard .unit {font-size:.82rem; font-weight:600; margin-left:.3rem;}

.rezim {border-radius:18px; padding:18px 20px; color:#fff; margin-bottom:14px;
  box-shadow:0 8px 20px rgba(6,40,61,.15);}
.rezim .t {font-size:.78rem; opacity:.9; letter-spacing:.08em; text-transform:uppercase;}
.rezim .n {font-size:1.6rem; font-weight:700; margin:.15rem 0 .4rem;}
.rezim .d {font-size:.88rem; opacity:.97; line-height:1.55;}

button[data-baseweb="tab"] {font-weight:600;}
div[data-testid="stExpander"] {border-radius:14px; background:#fff;}

.foot {text-align:center; color:#5a6f82; font-size:.82rem; padding:.6rem 0 1.2rem;}

@media (max-width: 900px) {
  .steps {grid-template-columns:1fr;}
  .pgrid {grid-template-columns:repeat(2,1fr);}
}
</style>
<div class="hero">
  <h1>🌊 Analisis Hidrolis Saluran Terbuka</h1>
  <p>Hitung debit, kecepatan, energi spesifik, bilangan Froude, dan kedalaman normal
  untuk penampang persegi panjang, trapesium, dan lingkaran parsial menggunakan rumus Manning.</p>
  <div class="chips">
    <span>📐 3 bentuk penampang</span><span>💧 Persamaan Manning</span>
    <span>🌀 Bilangan Froude</span><span>🔁 Trial and error</span>
  </div>
</div>
""")

# -------------------- TATA CARA PENGISIAN DATA --------------------
with st.expander("📖 Tata cara dan langkah pengisian data", expanded=True):
    html("""
    <div class="steps">
      <div class="step"><div class="no">1</div><h4>Pilih bentuk penampang</h4>
        <p>Di panel kiri, pilih <b>Persegi panjang</b>, <b>Trapesium</b>, atau <b>Lingkaran parsial</b>
        sesuai bentuk saluran yang dianalisis.</p></div>
      <div class="step"><div class="no">2</div><h4>Pilih jenis analisis</h4>
        <p><b>Kedalaman y diketahui</b> untuk menghitung debit dan parameter lain.
        <b>Debit Q diketahui</b> untuk mencari kedalaman aliran dengan trial and error.</p></div>
      <div class="step"><div class="no">3</div><h4>Isi dimensi saluran</h4>
        <p>Persegi panjang: isi <b>b</b>. Trapesium: isi <b>b</b> dan <b>z</b>.
        Lingkaran parsial: isi <b>diameter D</b>. Semua dalam satuan meter.</p></div>
      <div class="step"><div class="no">4</div><h4>Isi koefisien n dan kemiringan S</h4>
        <p><b>n</b> mengikuti material saluran (lihat tabel &quot;Nilai Manning yang umum&quot; di panel kiri).
        <b>S</b> adalah beda tinggi dasar dibagi panjang saluran (m/m).</p></div>
      <div class="step"><div class="no">5</div><h4>Isi data analisis</h4>
        <p>Mode y diketahui: isi <b>kedalaman y</b>. Mode Q diketahui: isi <b>debit Q</b>
        dan <b>toleransi</b> (semakin kecil, semakin teliti).</p></div>
      <div class="step"><div class="no">6</div><h4>Baca hasilnya</h4>
        <p>Hasil langsung muncul otomatis: gambar penampang, rezim aliran, kartu parameter,
        langkah perhitungan, tabel iterasi, dan kurva Q–y.</p></div>
    </div>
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
      • Ketik angka desimal pada kolom isian dengan tanda titik, misalnya <b>0.025</b>. Hasil ditampilkan dengan koma dan 2 angka di belakang koma.<br>
      • Pesan merah muncul bila data tidak valid, misalnya y ≥ D pada lingkaran parsial, atau debit melebihi kapasitas penampang.<br>
      • Perhitungan mengasumsikan aliran permanen seragam (persamaan Manning).
    </div>
    """)

# -------------------- SIDEBAR --------------------
with st.sidebar:
    html('<div class="side-head">⚙️ Data Masukan<small>Isi dari atas ke bawah</small></div>')

    html('<div class="side-sec">① Penampang dan analisis</div>')
    bentuk = st.radio(
        "Bentuk penampang",
        ["Persegi panjang", "Trapesium", "Lingkaran parsial"],
        index=1,
    )
    mode = st.radio(
        "Jenis analisis",
        ["Kedalaman y diketahui", "Debit Q diketahui"],
        index=0,
    )

    st.divider()
    html('<div class="side-sec">② Dimensi saluran</div>')
    if bentuk == "Lingkaran parsial":
        D = st.number_input("Diameter D (m)", min_value=0.01, value=1.5, step=0.1, format="%.3f",
                            help="Diameter dalam saluran lingkaran, dalam meter.")
        b, z = 0.0, 0.0
    else:
        b = st.number_input("Lebar dasar b (m)", min_value=0.01, value=4.0, step=0.1, format="%.3f",
                            help="Lebar dasar saluran, dalam meter.")
        z = st.number_input(
            "Kemiringan sisi z (H : V)",
            min_value=0.0,
            value=1.5 if bentuk == "Trapesium" else 0.0,
            step=0.1,
            format="%.3f",
            help="z = jarak horizontal untuk setiap 1 m naik vertikal. z = 0 berarti dinding tegak.",
        ) if bentuk == "Trapesium" else 0.0
        D = 1.5

    st.divider()
    html('<div class="side-sec">③ Parameter aliran</div>')
    n = st.number_input("Koefisien Manning n", min_value=0.001, value=0.025, step=0.001, format="%.4f",
                        help="Koefisien kekasaran dinding saluran. Lihat tabel nilai umum di bawah.")
    S = st.number_input("Kemiringan dasar S (m/m)", min_value=0.00001, value=0.0015, step=0.0001, format="%.5f",
                        help="Beda tinggi dasar saluran dibagi panjang saluran.")

    with st.expander("📋 Nilai Manning yang umum"):
        st.dataframe(pd.DataFrame({
            "Material": ["Beton halus", "Beton biasa", "Pasangan batu", "Tanah lurus bersih", "Tanah berumput", "Pipa PVC/plastik"],
            "n": [0.013, 0.015, 0.025, 0.022, 0.030, 0.011],
        }), hide_index=True, use_container_width=True)

    st.divider()
    html('<div class="side-sec">④ Data analisis</div>')
    if mode == "Kedalaman y diketahui":
        y_input = st.number_input("Kedalaman aliran y (m)", min_value=0.001, value=1.2, step=0.1, format="%.4f",
                                  help="Kedalaman air di dalam saluran, dalam meter.")
    else:
        Q_input = st.number_input("Debit diketahui Q (m³/s)", min_value=0.0001, value=9.568, step=0.5, format="%.4f",
                                  help="Debit yang ingin dilewatkan saluran.")
        toleransi = st.number_input("Toleransi (m³/s)", min_value=0.000001, value=0.001, step=0.0005, format="%.6f",
                                    help="Semakin kecil, semakin teliti, tetapi iterasi semakin banyak.")

# -------------------- HITUNG HASIL --------------------
galat = None
iterasi = []
if mode == "Kedalaman y diketahui":
    y_hasil = y_input
    if bentuk == "Lingkaran parsial" and y_hasil >= D:
        galat = "Untuk lingkaran parsial, kedalaman y harus lebih kecil dari diameter D."
else:
    y_hasil, iterasi = cari_y(bentuk, b, z, D, n, S, Q_input, toleransi)
    if y_hasil is None:
        galat = "Debit melebihi kapasitas maksimum penampang lingkaran parsial. Perbesar diameter atau kemiringan, atau kurangi debit."

if galat:
    st.error(galat)
else:
    h = hitung_semua(bentuk, y_hasil, b, z, D, n, S)

    judul("Hasil analisis")
    left, right = st.columns([1.05, 1])
    with left:
        with st.container(border=True):
            st.markdown(f"**Visualisasi penampang: {bentuk.lower()}**")
            st.plotly_chart(gambar_penampang(bentuk, h["y"], b, z, D), use_container_width=True)
    with right:
        kondisi, warna_rezim, deskripsi = REZIM[h["rezim"]]
        html(
            f'<div class="rezim" style="background:{warna_rezim}">'
            f'<div class="t">Rezim aliran · {kondisi}</div>'
            f'<div class="n">{h["rezim"]}</div>'
            f'<div class="d">{deskripsi}</div></div>'
        )
        mini = (
            kartu("Bilangan Froude (Fr)", fmt(h["Fr"]), "", "🌀", "#0f7fb8")
            + kartu("Kedalaman aliran (y)", fmt(h["y"]), "m", "📏", "#22b8cf")
        )
        html(f'<div class="pgrid2">{mini}</div>')

    judul("Parameter hidrolis")
    metrics = [
        ("Luas basah A", "A", "m²", "📐", "#0f7fb8"),
        ("Keliling basah P", "P", "m", "📏", "#22b8cf"),
        ("Lebar puncak T", "T", "m", "↔️", "#7c6bd6"),
        ("Jari-jari hidrolis R", "R", "m", "🔵", "#2fbf8f"),
        ("Kecepatan V", "V", "m/s", "💨", "#f2994a"),
        ("Debit Q", "Q", "m³/s", "💧", "#0f7fb8"),
        ("Energi spesifik E", "E", "m", "⚡", "#e0a800"),
        ("Kedalaman hidrolis Dh", "Dh", "m", "📊", "#ef5350"),
    ]
    isi_kartu = "".join(kartu(lab, fmt(h[key]), sat, ik, wr) for lab, key, sat, ik, wr in metrics)
    html(f'<div class="pgrid">{isi_kartu}</div>')

    # Tab: langkah perhitungan, (iterasi), kurva
    label_tab = ["🧮 Langkah perhitungan"]
    ada_iterasi = mode == "Debit Q diketahui" and bool(iterasi)
    if ada_iterasi:
        label_tab.append("🔁 Trial and error")
    label_tab.append("📈 Kurva debit–kedalaman")
    tab = st.tabs(label_tab)
    i_tab = 0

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

    if ada_iterasi:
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
                line=dict(color="#0f7fb8", width=3), marker=dict(size=7),
            ))
            chart.add_hline(y=Q_input, line_dash="dash", line_color="#c62828",
                            annotation_text="Q diketahui")
            chart.update_layout(
                height=320, xaxis_title="Iterasi", yaxis_title="Debit (m³/s)",
                margin=dict(l=10, r=10, t=30, b=10),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(gridcolor="rgba(15,127,184,0.12)"),
                xaxis_gridcolor="rgba(15,127,184,0.12)",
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
            line=dict(color="#0f7fb8", width=3),
        ))
        fig.add_trace(go.Scatter(
            x=[h["Q"]], y=[h["y"]], mode="markers",
            marker=dict(size=13, color="#c62828", line=dict(color="#fff", width=2)), name="Hasil"
        ))
        fig.update_layout(
            height=340, xaxis_title="Debit Q (m³/s)",
            yaxis_title="Kedalaman y (m)",
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(gridcolor="rgba(15,127,184,0.12)"),
            yaxis=dict(title="Kedalaman y (m)", gridcolor="rgba(15,127,184,0.12)"),
        )
        st.plotly_chart(fig, use_container_width=True)

# -------------------- TEORI DAN RUMUS --------------------
st.write("")
with st.expander("📐 Teori dan rumus dasar"):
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

html('<div class="foot">Laporan Algoritma Pemrograman Komputer · Teknik Sipil · Universitas Brawijaya · Aliran permanen seragam (Manning)</div>')
