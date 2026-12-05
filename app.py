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

    if abs(Fr - 1) < 0.001:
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
        fill="toself", fillcolor="rgba(30,155,215,0.48)",
        line=dict(color="#0f7fb8", width=2), name="Air",
        hoverinfo="skip"
    ))
    fig.add_trace(go.Scatter(
        x=[p[0] for p in wall], y=[p[1] for p in wall],
        mode="lines", line=dict(color="#8b654f", width=5),
        name="Dinding saluran", hoverinfo="skip"
    ))
    fig.add_hline(y=y, line_dash="dot", line_color="#0f7fb8", opacity=0.5)
    fig.update_layout(
        height=330, margin=dict(l=15, r=15, t=15, b=15),
        xaxis=dict(title="Lebar (m)", range=x_range, scaleanchor="y"),
        yaxis=dict(title="Tinggi (m)"),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def fmt(value, digits=4):
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# -------------------- TAMPILAN --------------------
st.markdown("""
<style>
.stApp {background: #eef5f8;}
.block-container {max-width: 1180px; padding-top: 2rem;}
.hero {
  background: radial-gradient(circle at 15% 0%, #0d5a86 0%, #06283d 65%);
  color: white; padding: 2rem 2rem 1.8rem; border-radius: 18px;
  margin-bottom: 1.4rem;
}
.hero h1 {color:white; font-size:2rem; margin:0;}
.hero p {color:#cfe6f2; margin:.6rem 0 0;}
div[data-testid="stMetric"] {
  background:#e6f1f6; border:1px solid #d3e2ea;
  padding:12px 14px; border-radius:12px;
}
.result-card {
  background:white; border:1px solid #d3e2ea;
  border-radius:15px; padding:16px 18px; margin-bottom:12px;
}
.small-muted {color:#5a6f82; font-size:.92rem;}
</style>
<div class="hero">
  <h1>🌊 Analisis Hidrolis Saluran Terbuka</h1>
  <p>Hitung debit, kecepatan, energi spesifik, bilangan Froude, dan kedalaman normal
  untuk penampang persegi panjang, trapesium, dan lingkaran parsial menggunakan rumus Manning.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Data Masukan")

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
    if bentuk == "Lingkaran parsial":
        D = st.number_input("Diameter D (m)", min_value=0.01, value=1.5, step=0.1, format="%.3f")
        b, z = 0.0, 0.0
    else:
        b = st.number_input("Lebar dasar b (m)", min_value=0.01, value=4.0, step=0.1, format="%.3f")
        z = st.number_input(
            "Kemiringan sisi z (H : V)",
            min_value=0.0,
            value=1.5 if bentuk == "Trapesium" else 0.0,
            step=0.1,
            format="%.3f",
            help="z = jarak horizontal untuk setiap 1 m naik vertikal. z = 0 berarti dinding tegak.",
        ) if bentuk == "Trapesium" else 0.0
        D = 1.5

    n = st.number_input("Koefisien Manning n", min_value=0.001, value=0.025, step=0.001, format="%.4f")
    pilihan_n = st.selectbox("Pilih nilai n umum (opsional)", [
        "Tidak mengubah nilai", "Beton halus (0,013)", "Beton biasa (0,015)",
        "Pasangan batu (0,025)", "Tanah berumput (0,030)", "PVC/plastik (0,011)"
    ])
    preset_n = {
        "Beton halus (0,013)": 0.013,
        "Beton biasa (0,015)": 0.015,
        "Pasangan batu (0,025)": 0.025,
        "Tanah berumput (0,030)": 0.030,
        "PVC/plastik (0,011)": 0.011,
    }
    if pilihan_n in preset_n:
        n = preset_n[pilihan_n]
        st.caption(f"Nilai n yang digunakan: {fmt(n, 4)}")

    S = st.number_input("Kemiringan dasar S (m/m)", min_value=0.00001, value=0.0015, step=0.0001, format="%.5f")
    st.divider()

    if mode == "Kedalaman y diketahui":
        y_input = st.number_input("Kedalaman aliran y (m)", min_value=0.001, value=1.2, step=0.1, format="%.4f")
    else:
        Q_input = st.number_input("Debit diketahui Q (m³/s)", min_value=0.0001, value=9.568, step=0.5, format="%.4f")
        toleransi = st.number_input("Toleransi (m³/s)", min_value=0.000001, value=0.001, step=0.0005, format="%.6f")

    with st.expander("📋 Nilai Manning yang umum"):
        st.dataframe(pd.DataFrame({
            "Material": ["Beton halus", "Beton biasa", "Pasangan batu", "Tanah lurus bersih", "Tanah berumput", "Pipa PVC/plastik"],
            "n": [0.013, 0.015, 0.025, 0.022, 0.030, 0.011],
        }), hide_index=True, use_container_width=True)

# Hitung hasil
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

    st.subheader("Hasil analisis")
    left, right = st.columns([1.05, 1])
    with left:
        st.markdown(f"**Visualisasi penampang: {bentuk.lower()}**")
        st.plotly_chart(gambar_penampang(bentuk, h["y"], b, z, D), use_container_width=True)
    with right:
        st.markdown("**Rezim aliran**")
        if h["rezim"] == "SUBKRITIS":
            st.success("SUBKRITIS — Fr < 1")
            st.info("Aliran relatif tenang, kedalaman cenderung besar, dan dipengaruhi kondisi hilir.")
        elif h["rezim"] == "KRITIS":
            st.warning("KRITIS — Fr ≈ 1")
            st.info("Kondisi peralihan; energi spesifik minimum untuk debit tersebut.")
        else:
            st.error("SUPERKRITIS — Fr > 1")
            st.info("Aliran relatif deras, kedalaman cenderung kecil, dan dipengaruhi kondisi hulu.")
        st.metric("Bilangan Froude (Fr)", fmt(h["Fr"]))
        st.metric("Kedalaman aliran (y)", f'{fmt(h["y"])} m')

    st.markdown("### Parameter hidrolis")
    metrics = [
        ("Luas basah A", "A", "m²"),
        ("Keliling basah P", "P", "m"),
        ("Lebar puncak T", "T", "m"),
        ("Jari-jari hidrolis R", "R", "m"),
        ("Kecepatan V", "V", "m/s"),
        ("Debit Q", "Q", "m³/s"),
        ("Energi spesifik E", "E", "m"),
        ("Kedalaman hidrolis Dh", "Dh", "m"),
    ]
    cols = st.columns(4)
    for i, (label, key, unit) in enumerate(metrics):
        cols[i % 4].metric(label, f'{fmt(h[key])} {unit}')

    with st.expander("🧮 Langkah perhitungan dengan substitusi angka", expanded=True):
        if bentuk == "Persegi panjang":
            st.latex(rf"A = b \times y = {fmt(b,3)} \times {fmt(h['y'],3)} = {fmt(h['A'])}\ \mathrm{{m^2}}")
            st.latex(rf"P = b + 2y = {fmt(b,3)} + 2({fmt(h['y'],3)}) = {fmt(h['P'])}\ \mathrm{{m}}")
        elif bentuk == "Trapesium":
            st.latex(rf"A = y(b+zy) = {fmt(h['y'],3)}({fmt(b,3)}+{fmt(z,3)}\times{fmt(h['y'],3)}) = {fmt(h['A'])}\ \mathrm{{m^2}}")
            st.latex(rf"P = b+2y\sqrt{{1+z^2}} = {fmt(h['P'])}\ \mathrm{{m}}")
        else:
            theta = 2 * math.acos(1 - 2 * h["y"] / D)
            st.latex(rf"\theta = 2\cos^{{-1}}(1-2y/D) = {fmt(theta)}\ \mathrm{{rad}}")
            st.latex(rf"A = D^2(\theta-\sin\theta)/8 = {fmt(h['A'])}\ \mathrm{{m^2}}")
            st.latex(rf"P = D\theta/2 = {fmt(h['P'])}\ \mathrm{{m}}")

        st.latex(rf"R = A/P = {fmt(h['A'])}/{fmt(h['P'])} = {fmt(h['R'])}\ \mathrm{{m}}")
        st.latex(rf"V = \frac{{1}}{{n}}R^{{2/3}}S^{{1/2}} = {fmt(h['V'])}\ \mathrm{{m/s}}")
        st.latex(rf"Q = A\times V = {fmt(h['A'])}\times{fmt(h['V'])} = {fmt(h['Q'])}\ \mathrm{{m^3/s}}")
        st.latex(rf"E = y+\frac{{V^2}}{{2g}} = {fmt(h['E'])}\ \mathrm{{m}}")
        st.latex(rf"D_h = A/T = {fmt(h['Dh'])}\ \mathrm{{m}}")
        st.latex(rf"Fr = \frac{{V}}{{\sqrt{{gD_h}}}} = {fmt(h['Fr'])}")

    if mode == "Debit Q diketahui" and iterasi:
        st.subheader("Proses Trial and Error (metode bagi dua)")
        st.caption("Jika Q hitung lebih kecil dari Q diketahui, batas bawah dinaikkan. Jika lebih besar, batas atas diturunkan. Proses berhenti saat selisih sudah masuk toleransi.")
        df = pd.DataFrame(iterasi)
        st.dataframe(
            df.style.format({
                "ya (m)": "{:.5f}", "yb (m)": "{:.5f}", "y (m)": "{:.5f}",
                "Q hitung (m³/s)": "{:.5f}", "Selisih (m³/s)": "{:+.5f}",
            }),
            use_container_width=True,
            hide_index=True,
            height=350,
        )
        chart = go.Figure()
        chart.add_trace(go.Scatter(
            x=df["Iterasi"], y=df["Q hitung (m³/s)"],
            mode="lines+markers", name="Q hitung"
        ))
        chart.add_hline(y=Q_input, line_dash="dash", line_color="#c62828",
                        annotation_text="Q diketahui")
        chart.update_layout(
            height=320, xaxis_title="Iterasi", yaxis_title="Debit (m³/s)",
            margin=dict(l=10, r=10, t=30, b=10)
        )
        st.plotly_chart(chart, use_container_width=True)
        if len(iterasi) == MAX_ITER and abs(iterasi[-1]["Selisih (m³/s)"]) > toleransi:
            st.warning("Batas 200 iterasi tercapai sebelum toleransi terpenuhi.")

    with st.expander("📈 Kurva debit terhadap kedalaman"):
        ymax = 0.99 * D if bentuk == "Lingkaran parsial" else max(2 * h["y"], 0.5)
        depths = [ymax * i / 100 for i in range(1, 101)]
        flows = [debit(bentuk, yy, b, z, D, n, S) for yy in depths]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=flows, y=depths, mode="lines", name="Kurva Q(y)"))
        fig.add_trace(go.Scatter(
            x=[h["Q"]], y=[h["y"]], mode="markers",
            marker=dict(size=12, color="#c62828"), name="Hasil"
        ))
        fig.update_layout(
            height=340, xaxis_title="Debit Q (m³/s)",
            yaxis_title="Kedalaman y (m)",
            margin=dict(l=10, r=10, t=10, b=10)
        )
        st.plotly_chart(fig, use_container_width=True)

# -------------------- TEORI DAN ALGORITMA --------------------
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
    st.dataframe(pd.DataFrame({
        "Penampang": ["Persegi panjang", "Trapesium", "Lingkaran parsial"],
        "Luas basah A": ["b·y", "y(b + z·y)", "D²(θ − sin θ)/8"],
        "Keliling basah P": ["b + 2y", "b + 2y√(1+z²)", "D·θ/2"],
        "Lebar puncak T": ["b", "b + 2z·y", "2√(y(D − y))"],
    }), hide_index=True, use_container_width=True)

    st.markdown("**Klasifikasi rezim aliran**")
    st.write("- Fr < 1: subkritis — relatif tenang.")
    st.write("- Fr ≈ 1: kritis — kondisi peralihan.")
    st.write("- Fr > 1: superkritis — relatif deras.")

with st.expander("🧭 Algoritma dan flowchart"):
    st.markdown("""
1. Mulai dan tetapkan percepatan gravitasi `g = 9,81 m/s²`.
2. Pilih bentuk penampang: persegi panjang, trapesium, atau lingkaran parsial.
3. Masukkan dimensi penampang, koefisien Manning `n`, dan kemiringan dasar `S`.
4. Pilih jenis analisis: kedalaman `y` diketahui atau debit `Q` diketahui.
5. Jika `y` diketahui, langsung hitung geometri dan parameter hidrolis.
6. Jika `Q` diketahui, cari `y` menggunakan Trial and Error metode bagi dua.
7. Hitung `A`, `P`, `T`, `R`, `V`, `Q`, `E`, `Dh`, dan `Fr`.
8. Tentukan rezim aliran berdasarkan bilangan Froude.
9. Tampilkan hasil perhitungan, tabel iterasi, dan grafik.
    """)
    st.graphviz_chart("""
digraph {
  rankdir=TB;
  node [shape=box, style="rounded,filled", fillcolor="#e6f1f6", color="#0f7fb8"];
  mulai [label="MULAI", shape=oval, fillcolor="#d9f3e4"];
  input [label="Input bentuk dan parameter saluran"];
  pilih [label="y diketahui?", shape=diamond, fillcolor="#fff1d6"];
  y [label="Input kedalaman y"];
  q [label="Input debit Q dan toleransi"];
  trial [label="Trial and Error metode bagi dua"];
  hitung [label="Hitung A, P, T, R, V, Q, E, Dh, Fr"];
  rezim [label="Tentukan rezim aliran"];
  output [label="Tampilkan hasil"];
  selesai [label="SELESAI", shape=oval, fillcolor="#d9f3e4"];
  mulai -> input -> pilih;
  pilih -> y [label="Ya"];
  pilih -> q [label="Tidak"];
  y -> hitung;
  q -> trial -> hitung;
  hitung -> rezim -> output -> selesai;
}
""", use_container_width=True)

st.divider()
st.caption("Laporan Algoritma Pemrograman Komputer · Teknik Sipil · Universitas Brawijaya · Aliran permanen seragam (Manning)")
