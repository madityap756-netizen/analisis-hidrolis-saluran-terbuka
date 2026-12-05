APLIKASI STREAMLIT - ANALISIS HIDROLIS SALURAN TERBUKA

CARA MENJALANKAN DI WINDOWS / VS CODE

1. Ekstrak ZIP ini (klik kanan > Extract All).
2. Buka VS Code.
3. Pilih File > Open Folder.
4. Pilih folder Hidrolis_Streamlit_HTML hasil ekstrak.
5. Pilih Terminal > New Terminal.
6. Pastikan terminal berada di folder yang berisi app.py.
7. Jalankan perintah instalasi:

   py -m pip install -r requirements.txt

8. Setelah instalasi selesai, jalankan:

   py -m streamlit run app.py

9. Browser akan terbuka. Jika belum, buka:
   http://localhost:8501

FILE DI DALAM FOLDER
- app.py: aplikasi Streamlit
- requirements.txt: daftar library yang diperlukan
- README.txt: panduan ini

CATATAN
File HTML yang diberikan sudah dikonversi menjadi aplikasi Streamlit.
Aplikasi ini memakai Python, Streamlit, Pandas, dan Plotly.
