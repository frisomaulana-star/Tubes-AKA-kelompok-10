"""
grafik.py - Grafik T(n) terhadap ukuran input n (analisis kompleksitas empiris).

Mengukur waktu jalan algoritma di algoritma.py untuk beberapa nilai n, lalu
menggambarnya bersama kurva teori c * f(n). Untuk penghitungan total keranjang,
versi REKURSIF dan ITERATIF digambar dalam satu grafik agar mudah dibandingkan.
Digambar dengan Canvas Tkinter, jadi tidak perlu pustaka tambahan.
"""
import math
import random
import time
import tkinter as tk
from tkinter import ttk

import algoritma as alg

HIJAU = "#10A37F"


# ------------------------------------------------------------ data uji
def _data_sort(n):
    rnd = random.Random(1)
    return [rnd.randint(0, 10 ** 6) for _ in range(n)]


def _data_total(n):
    """Keranjang berisi n item (harga & qty bervariasi)."""
    return [{"harga": 1000 + (i % 50), "qty": 1 + (i % 5)} for i in range(n)]


def _data_cari(n):
    return [{"kode": f"P{i:07d}"} for i in range(n)]


# Tiap algoritma punya satu/lebih "seri" (garis pada grafik).
ALGORITMA = {
    "Hitung Total: Rekursif vs Iteratif": dict(
        buat=_data_total, teori=lambda n: n, notasi="O(n)",
        seri=[dict(nama="Rekursif", jalan=lambda d: alg.hitung_total(d), ulang=5),
              dict(nama="Iteratif", jalan=lambda d: alg.hitung_total_iteratif(d), ulang=5)]),
    "Merge Sort": dict(
        buat=_data_sort, teori=lambda n: n * math.log2(max(n, 2)), notasi="O(n log n)",
        seri=[dict(nama="Merge Sort", jalan=lambda d: alg.merge_sort(d), ulang=1)]),
    "Binary Search (kasus terburuk)": dict(
        buat=_data_cari, teori=lambda n: math.log2(max(n, 2)), notasi="O(log n)",
        seri=[dict(nama="Binary Search", jalan=lambda d: alg.binary_search(d, "Q"), ulang=3000)]),
}


def ukur(jalan, ulang, data):
    """Waktu rata-rata satu pemanggilan (detik); diambil yang terbaik dari 3 percobaan."""
    terbaik = float("inf")
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(ulang):
            jalan(data)
        terbaik = min(terbaik, (time.perf_counter() - t0) / ulang)
    return terbaik


SKALA_BERTINGKAT = [10, 50, 100, 250, 500, 1000, 2000, 4000, 8000]


def tabel_teks(ns, ti, tr, faktor, sat, tandai=None):
    """Tabel perbandingan: n | Iteratif | Rekursif | Rek/Iter (monospace, rata kanan)."""
    baris = [f"{'n':>7}  {f'Iteratif ({sat})':>16}  {f'Rekursif ({sat})':>16}  {'Rek/Iter':>9}"]
    for n, a, b in zip(ns, ti, tr):
        r = b / a if a > 0 else 0.0
        s = f"{n:>7,}  {a * faktor:>16.4f}  {b * faktor:>16.4f}  {r:>8.2f}x"
        if tandai is not None and n == tandai:
            s += "  <- ini"
        baris.append(s)
    return "\n".join(baris)


def tabel_teks_tunggal(ns, ts, c, teori, faktor, sat):
    """Tabel untuk satu algoritma: n | T(n) hasil ukur | c*f(n) kurva teori."""
    baris = [f"{'n':>7}  {f'T(n) ukur ({sat})':>20}  {f'teori c*f(n) ({sat})':>22}"]
    for n, t in zip(ns, ts):
        baris.append(f"{n:>7,}  {t * faktor:>20.4f}  {c * teori(n) * faktor:>22.4f}")
    return "\n".join(baris)


# ------------------------------------------------------------ sumbu
def _tick_bagus(vmax, target=5):
    """Daftar tick 0..atas dengan langkah 'bulat' (1, 2, 2.5, 5 x 10^k)."""
    if vmax <= 0:
        return [0, 1]
    mentah = vmax / target
    mag = 10 ** math.floor(math.log10(mentah))
    langkah = 10 * mag
    for m in (1, 2, 2.5, 5, 10):
        if mentah <= m * mag:
            langkah = m * mag
            break
    return [langkah * i for i in range(int(math.ceil(vmax / langkah - 1e-9)) + 1)]


def _fmt(v):
    return f"{v:g}"


# ------------------------------------------------------------ jendela
class JendelaGrafik(tk.Toplevel):
    def __init__(self, master, C, font):
        super().__init__(master)
        self.C, self.F = C, font
        self.warna = [C["primary"], HIJAU]
        self.title("Grafik T(n) terhadap ukuran input n")
        self.geometry("1120x720")
        self.minsize(860, 600)
        self.configure(bg=C["bg"])
        self.hasil = None   # dict: nama, notasi, teori, ns, seri=[{nama, ts, c}]

        self._buat_kontrol()
        self._buat_isi()
        self.canvas.bind("<Configure>", lambda _e: self._gambar())
        self._gambar()

    # --------------------------------------------------------- UI
    def _buat_kontrol(self):
        C, F = self.C, self.F
        bar = tk.Frame(self, bg=C["card"], highlightbackground=C["line"], highlightthickness=1)
        bar.pack(fill="x", padx=14, pady=(14, 8))
        isi = tk.Frame(bar, bg=C["card"])
        isi.pack(fill="x", padx=12, pady=10)

        def lbl(t):
            tk.Label(isi, text=t, bg=C["card"], fg=C["muted"], font=(F, 9)).pack(side="left", padx=(10, 4))

        lbl("Algoritma")
        self.var_algo = tk.StringVar(value="Hitung Total: Rekursif vs Iteratif")
        ttk.Combobox(isi, textvariable=self.var_algo, values=list(ALGORITMA),
                     state="readonly", width=30).pack(side="left")

        lbl("n maksimum")
        self.var_nmax = tk.IntVar(value=8000)
        tk.Spinbox(isi, from_=100, to=8000, increment=100, textvariable=self.var_nmax, width=6,
                   relief="flat", highlightbackground=C["line"], highlightthickness=1).pack(side="left")

        lbl("Jumlah titik")
        self.var_titik = tk.IntVar(value=8)
        tk.Spinbox(isi, from_=3, to=15, textvariable=self.var_titik, width=4,
                   relief="flat", highlightbackground=C["line"], highlightthickness=1).pack(side="left")

        lbl("Pilihan n")
        self.var_skala = tk.StringVar(value="Bertingkat 10-8000")
        ttk.Combobox(isi, textvariable=self.var_skala, values=["Bertingkat 10-8000", "Merata"],
                     state="readonly", width=16).pack(side="left")

        self.btn = tk.Label(isi, text="Jalankan", bg=C["primary"], fg="white", cursor="hand2",
                            font=(F, 10, "bold"), padx=16, pady=6)
        self.btn.pack(side="right")
        self.btn.bind("<Button-1>", lambda _e: self.jalankan())
        self.btn.bind("<Enter>", lambda _e: self.btn.config(bg=C["primary_d"]))
        self.btn.bind("<Leave>", lambda _e: self.btn.config(bg=C["primary"]))

    def _buat_isi(self):
        C, F = self.C, self.F
        isi = tk.Frame(self, bg=C["bg"])
        isi.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        isi.columnconfigure(0, weight=1)
        isi.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(isi, bg=C["card"], highlightbackground=C["line"], highlightthickness=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        samping = tk.Frame(isi, bg=C["bg"], width=290)
        samping.grid(row=0, column=1, sticky="ns", padx=(12, 0))
        samping.pack_propagate(False)
        tk.Label(samping, text="Keterangan", bg=C["bg"], fg=C["ink"],
                 font=(F, 11, "bold"), anchor="w").pack(fill="x", pady=(0, 6))
        self.lbl_info = tk.Label(samping, text="", bg=C["bg"], fg=C["muted"], font=(F, 9),
                                 justify="left", anchor="nw", wraplength=280)
        self.lbl_info.pack(fill="x")

        # tabel hasil pengukuran, tepat di bawah grafik
        tabel = tk.Frame(isi, bg=C["bg"])
        tabel.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        tabel.columnconfigure(0, weight=1)
        self.txt = tk.Text(tabel, height=11, font=("Courier New", 9), relief="flat", bg="white", wrap="none",
                           highlightbackground=C["line"], highlightthickness=1, padx=10, pady=6)
        sbt = ttk.Scrollbar(tabel, orient="vertical", command=self.txt.yview)
        self.txt.configure(yscrollcommand=sbt.set)
        self.txt.grid(row=0, column=0, sticky="ew")
        sbt.grid(row=0, column=1, sticky="ns")
        self._set_tabel("Tabel hasil pengukuran akan muncul di sini setelah klik Jalankan.")

        self.lbl_status = tk.Label(self, text="Pilih algoritma lalu klik Jalankan.", bg=C["bg"],
                                   fg=C["muted"], font=(F, 9), anchor="w")
        self.lbl_status.pack(fill="x", padx=16, pady=(0, 10))

    # ------------------------------------------------------ ukur
    def jalankan(self):
        try:
            nmax = max(100, min(8000, int(self.var_nmax.get())))
            titik = max(3, min(15, int(self.var_titik.get())))
        except (ValueError, tk.TclError):
            self.lbl_status.config(text="n maksimum dan jumlah titik harus berupa angka.")
            return
        nama = self.var_algo.get()
        spec = ALGORITMA[nama]
        if self.var_skala.get().startswith("Bertingkat"):
            ns = sorted({n for n in SKALA_BERTINGKAT if n <= nmax} | {nmax})
        else:
            ns = sorted({max(2, round(nmax * (k + 1) / titik)) for k in range(titik)})
        seri = [dict(nama=s["nama"], ts=[]) for s in spec["seri"]]

        self.lbl_status.config(text=f"Mengukur {nama} ...")
        self.update_idletasks()
        for n in ns:
            data = spec["buat"](n)
            for s, sp in zip(seri, spec["seri"]):
                s["ts"].append(ukur(sp["jalan"], sp["ulang"], data))
            self.lbl_status.config(text=f"Mengukur {nama}: n = {n} ...")
            self.update()

        f = [spec["teori"](n) for n in ns]
        for s in seri:   # c dicocokkan dengan kuadrat terkecil
            s["c"] = sum(t * x for t, x in zip(s["ts"], f)) / sum(x * x for x in f)
        self.hasil = dict(nama=nama, notasi=spec["notasi"], teori=spec["teori"], ns=ns, seri=seri)
        self.lbl_status.config(text=f"Selesai: {nama}, {len(ns)} titik, n = {ns[0]} sampai {ns[-1]}.")
        self._isi_tabel()
        self._gambar()

    def _satuan(self, maks):
        if maks < 1e-3:
            return 1e6, "µs"
        if maks < 1:
            return 1e3, "ms"
        return 1.0, "detik"

    def _set_tabel(self, teks):
        self.txt.config(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("1.0", teks)
        self.txt.config(state="disabled")

    def _isi_tabel(self):
        h = self.hasil
        seri = h["seri"]
        faktor, sat = self._satuan(max(max(s["ts"]) for s in seri))
        banding = len(seri) == 2
        if banding:
            rek = next(s for s in seri if s["nama"] == "Rekursif")
            ite = next(s for s in seri if s["nama"] == "Iteratif")
            self._set_tabel(tabel_teks(h["ns"], ite["ts"], rek["ts"], 1e6, "µs"))   # tabel selalu dalam µs
        else:
            self._set_tabel(tabel_teks_tunggal(h["ns"], seri[0]["ts"], seri[0]["c"], h["teori"], 1e6, "µs"))

        teks = f"Satuan sumbu grafik: {sat} (tabel: µs)\nKompleksitas teori: {h['notasi']}\n"
        if banding:
            rasio = sum(rek["ts"][i] / ite["ts"][i] for i in range(len(h["ns"]))) / len(h["ns"])
            teks += (f"Rekursif rata-rata {rasio:.2f}x lebih lama dari iteratif.\n\n"
                     f"Waktu: keduanya O(n), grafik sama-sama berbentuk garis lurus; "
                     f"beda ada pada konstanta (overhead pemanggilan fungsi).\n"
                     f"Memori: rekursif O(n) (n lapis call stack, untuk n = {h['ns'][-1]} "
                     f"ada {h['ns'][-1] + 1} lapis), iteratif O(1).\n\n")
        teks += "Garis putus-putus = kurva teori c · f(n); c dicocokkan ke data."
        self.lbl_info.config(text=teks)

    # ----------------------------------------------------- gambar
    def _gambar(self):
        C, F = self.C, self.F
        cv = self.canvas
        cv.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        if not self.hasil:
            cv.create_text(w / 2, h / 2, text="Klik 'Jalankan' untuk membuat grafik T(n) vs n",
                           fill=C["muted"], font=(F, 12))
            return

        r = self.hasil
        ns, seri = r["ns"], r["seri"]
        kurva_n = [ns[0] + (ns[-1] - ns[0]) * i / 60 for i in range(61)]
        kurva = [[s["c"] * r["teori"](n) for n in kurva_n] for s in seri]
        ymaks = max(max(max(s["ts"]) for s in seri), max(max(k) for k in kurva))
        faktor, sat = self._satuan(ymaks)

        kiri, kanan, atas, bawah = 78, 24, 66, 56
        pw, ph = w - kiri - kanan, h - atas - bawah
        xticks = _tick_bagus(max(ns))
        yticks = _tick_bagus(ymaks * faktor)
        xtop, ytop = xticks[-1], yticks[-1]

        def px(n):
            return kiri + n / xtop * pw

        def py(t_unit):
            return atas + ph - t_unit / ytop * ph

        judul = " vs ".join(s["nama"] for s in seri) if len(seri) > 1 else seri[0]["nama"]
        cv.create_text(kiri, 18, anchor="w", fill=C["ink"], font=(F, 12, "bold"),
                       text=f"T(n): {judul}  -  teori {r['notasi']}")
        for v in yticks:
            y = py(v)
            cv.create_line(kiri, y, kiri + pw, y, fill=C["line"])
            cv.create_text(kiri - 8, y, anchor="e", text=_fmt(v), fill=C["muted"], font=(F, 9))
        for v in xticks:
            x = px(v)
            cv.create_line(x, atas + ph, x, atas + ph + 4, fill=C["muted"])
            cv.create_text(x, atas + ph + 16, text=_fmt(v), fill=C["muted"], font=(F, 9))
        cv.create_line(kiri, atas, kiri, atas + ph, fill=C["muted"])
        cv.create_line(kiri, atas + ph, kiri + pw, atas + ph, fill=C["muted"])
        cv.create_text(kiri + pw / 2, h - 12, text="n (ukuran input = jumlah item)", fill=C["ink"],
                       font=(F, 10, "bold"))
        cv.create_text(16, atas + ph / 2, text=f"T(n) ({sat})", angle=90, fill=C["ink"],
                       font=(F, 10, "bold"))

        for idx, s in enumerate(seri):
            warna = self.warna[idx % len(self.warna)]
            pts = []
            for n, t in zip(kurva_n, kurva[idx]):
                pts += [px(n), py(t * faktor)]
            cv.create_line(*pts, fill=warna, width=1, dash=(6, 4), smooth=True)
            pts = []
            for n, t in zip(ns, s["ts"]):
                pts += [px(n), py(t * faktor)]
            if len(ns) > 1:
                cv.create_line(*pts, fill=warna, width=2)
            for n, t in zip(ns, s["ts"]):
                x, y = px(n), py(t * faktor)
                cv.create_oval(x - 4, y - 4, x + 4, y + 4, fill=warna, outline="white", width=1)

        # legenda (di atas area plot)
        lx, ly = kiri, 42
        for idx, s in enumerate(seri):
            warna = self.warna[idx % len(self.warna)]
            cv.create_line(lx, ly, lx + 26, ly, fill=warna, width=2)
            cv.create_oval(lx + 9, ly - 4, lx + 17, ly + 4, fill=warna, outline="white")
            teks = f"{s['nama']} (ukur)"
            cv.create_text(lx + 34, ly, anchor="w", text=teks, fill=C["ink"], font=(F, 9))
            lx += 34 + 8 * len(teks) + 18
        cv.create_line(lx, ly, lx + 26, ly, fill=C["muted"], width=1, dash=(6, 4))
        cv.create_text(lx + 34, ly, anchor="w", text=f"teori c · {r['notasi']}",
                       fill=C["ink"], font=(F, 9))


def buka(master, C, font):
    JendelaGrafik(master, C, font)


# ------------------------------------------------------------ grafik untuk struk
ORANYE = "#F59E0B"


def ukur_banding(n_item, tr_us, ti_us, nmax=1500, titik=8):
    """Waktu rekursif vs iteratif untuk beberapa n. Titik n = n_item memakai nilai transaksi
    sebenarnya (tr_us, ti_us dalam mikrodetik), sisanya diukur ulang dengan data uji."""
    spec = ALGORITMA["Hitung Total: Rekursif vs Iteratif"]
    rek, ite = spec["seri"]
    n_item = max(1, n_item)
    ns = sorted({n_item} | {round(nmax * (k + 1) / titik) for k in range(titik)})
    tr, ti = [], []
    for n in ns:
        if n == n_item:
            tr.append(tr_us / 1e6)
            ti.append(ti_us / 1e6)
        else:
            d = spec["buat"](n)
            tr.append(ukur(rek["jalan"], rek["ulang"], d))
            ti.append(ukur(ite["jalan"], ite["ulang"], d))
    return dict(n=n_item, ns=ns, tr=tr, ti=ti)


def _plot(cv, C, F, x, y, w, h, judul, seri, ns, tandai):
    """Satu grafik garis di dalam kotak (x, y, w, h). seri = [(nama, [y...], warna), ...]."""
    kiri, kanan, atas, bawah = 58, 16, 44, 34
    px0, py0 = x + kiri, y + atas
    pw, ph = w - kiri - kanan, h - atas - bawah
    yticks = _tick_bagus(max(max(v) for _, v, _ in seri), 4)
    xticks = _tick_bagus(max(ns), 5)
    ytop, xtop = yticks[-1], xticks[-1]

    def px(n):
        return px0 + n / xtop * pw

    def py(v):
        return py0 + ph - v / ytop * ph

    cv.create_text(x + 4, y + 10, anchor="w", text=judul, fill=C["ink"], font=(F, 10, "bold"))
    # legenda
    lx = x + 4
    ly = y + 28
    for nama, _v, warna in seri:
        cv.create_line(lx, ly, lx + 20, ly, fill=warna, width=2)
        cv.create_oval(lx + 7, ly - 3, lx + 13, ly + 3, fill=warna, outline="white")
        cv.create_text(lx + 26, ly, anchor="w", text=nama, fill=C["ink"], font=(F, 9))
        lx += 26 + 8 * len(nama) + 14
    cv.create_oval(lx + 5, ly - 5, lx + 15, ly + 5, outline=ORANYE, width=2)
    cv.create_text(lx + 22, ly, anchor="w", text=f"transaksi ini (n={tandai})", fill=C["ink"], font=(F, 9))

    for v in yticks:
        yy = py(v)
        cv.create_line(px0, yy, px0 + pw, yy, fill=C["line"])
        cv.create_text(px0 - 6, yy, anchor="e", text=_fmt(round(v, 3)), fill=C["muted"], font=(F, 8))
    for v in xticks:
        xx = px(v)
        cv.create_line(xx, py0 + ph, xx, py0 + ph + 3, fill=C["muted"])
        cv.create_text(xx, py0 + ph + 13, text=_fmt(v), fill=C["muted"], font=(F, 8))
    cv.create_line(px0, py0, px0, py0 + ph, fill=C["muted"])
    cv.create_line(px0, py0 + ph, px0 + pw, py0 + ph, fill=C["muted"])
    cv.create_text(px0 + pw / 2, y + h - 6, text="n (jumlah item)", fill=C["muted"], font=(F, 8))

    for nama, v, warna in seri:
        pts = []
        for n, t in zip(ns, v):
            pts += [px(n), py(t)]
        cv.create_line(*pts, fill=warna, width=2)
        for n, t in zip(ns, v):
            cv.create_oval(px(n) - 3, py(t) - 3, px(n) + 3, py(t) + 3, fill=warna, outline="white")
    for nama, v, warna in seri:   # tandai titik transaksi ini
        i = ns.index(tandai)
        cv.create_oval(px(tandai) - 6, py(v[i]) - 6, px(tandai) + 6, py(v[i]) + 6, outline=ORANYE, width=2)


def gambar_grafik_banding(cv, C, F, data):
    """Dua grafik garis rekursif vs iteratif: waktu T(n) dan memori M(n) (lapis call stack)."""
    cv.delete("all")
    w, h = cv.winfo_width(), cv.winfo_height()
    if w < 250 or h < 300:
        return
    ns = data["ns"]
    faktor, sat = (1e6, "µs") if max(data["tr"] + data["ti"]) < 1e-3 else (1e3, "ms")
    tinggi = (h - 20) // 2
    _plot(cv, C, F, 8, 4, w - 16, tinggi,
          f"Waktu jalan T(n) dalam {sat}  -  keduanya O(n)",
          [("Rekursif", [t * faktor for t in data["tr"]], C["primary"]),
           ("Iteratif", [t * faktor for t in data["ti"]], HIJAU)],
          ns, data["n"])
    _plot(cv, C, F, 8, 12 + tinggi, w - 16, tinggi,
          "Memori M(n): lapis call stack  -  rekursif O(n), iteratif O(1)",
          [("Rekursif", [n + 1 for n in ns], C["primary"]),
           ("Iteratif", [1 for _ in ns], HIJAU)],
          ns, data["n"])


def tabel_teks_data(data):
    """Tabel untuk data dari ukur_banding(); baris transaksi yang baru dibayar diberi tanda."""
    return tabel_teks(data["ns"], data["ti"], data["tr"], 1e6, "µs", data["n"])
