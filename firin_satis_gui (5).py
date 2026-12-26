"""Ekmek Fırını Satış Programı - Grafik Arayüz
Çalıştırmak için: python3 firin_satis_gui.py
Eski sürümle aynı dosyaları kullanır: urunler.json ve satislar.csv
(Dosyalar, bu programın bulunduğu klasörde tutulur.)
"""
import csv
import hashlib
import hmac
import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog, ttk

KLASOR = os.path.dirname(os.path.abspath(__file__))
URUN_DOSYASI = os.path.join(KLASOR, "urunler.json")
SATIS_DOSYASI = os.path.join(KLASOR, "satislar.csv")
KULLANICI_DOSYASI = os.path.join(KLASOR, "kullanicilar.json")
STOK_DOSYASI = os.path.join(KLASOR, "stok.json")
DUSUK_STOK = 5  # stok bu sayıya düşünce ürün düğmesi kırmızı olur
VARSAYILAN_URUNLER = {
    "Ekmek": 10.0,
    "Simit": 15.0,
    "Poğaça": 20.0,
    "Börek": 40.0,
    "Çörek": 25.0,
}


def urunleri_kaydet(urunler):
    with open(URUN_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(urunler, f, ensure_ascii=False, indent=2)


def urunleri_yukle():
    if os.path.exists(URUN_DOSYASI):
        with open(URUN_DOSYASI, encoding="utf-8") as f:
            return json.load(f)
    urunleri_kaydet(VARSAYILAN_URUNLER)
    return dict(VARSAYILAN_URUNLER)


def sayiya_cevir(metin):
    """'12,5' veya '12.5' -> 12.5; geçersizse None."""
    try:
        return float(metin.strip().replace(",", "."))
    except ValueError:
        return None


def stoklari_yukle():
    """stok.json: yalnızca stoku takip edilen ürünler yer alır (ürün adı -> adet)."""
    if os.path.exists(STOK_DOSYASI):
        try:
            with open(STOK_DOSYASI, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            return {}
    return {}


def stoklari_kaydet(stok):
    with open(STOK_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(stok, f, ensure_ascii=False, indent=2)


def ay_ozeti(satirlar, ay):
    """Verilen ay (YYYY-AA) için ürün, gün ve ödeme türü toplamlarını döner."""
    urunler, gunler = {}, {}
    nakit = kart = 0.0
    for s_ in satirlar:
        if not s_["tarih"].startswith(ay):
            continue
        tutar = float(s_["tutar"])
        u = urunler.setdefault(s_["urun"], [0, 0.0])
        u[0] += int(s_["adet"])
        u[1] += tutar
        gunler[s_["tarih"]] = gunler.get(s_["tarih"], 0.0) + tutar
        nakit += float(s_["nakit"])
        kart += float(s_["kart"])
    return urunler, gunler, nakit, kart


ROL_YONETICI = "yönetici"
ROL_KASIYER = "kasiyer"


def sifre_ozeti(sifre):
    """Şifre düz yazı olarak saklanmaz; rastgele tuzla özeti saklanır."""
    tuz = os.urandom(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), tuz, 200_000)
    return {"tuz": tuz.hex(), "ozet": ozet.hex()}


def sifre_dogru_mu(sifre, kayit):
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"),
                               bytes.fromhex(kayit["tuz"]), 200_000)
    return hmac.compare_digest(ozet.hex(), kayit["ozet"])


def sifre_kontrol(sifre):
    return "Şifre en az 4 karakter olmalı." if len(sifre) < 4 else None


def kullanicilari_yukle():
    """Dosya yoksa boş sözlük döner; dosya bozuksa ValueError verir."""
    if not os.path.exists(KULLANICI_DOSYASI):
        return {}
    with open(KULLANICI_DOSYASI, encoding="utf-8") as f:
        veri = json.load(f)
    if not isinstance(veri, dict):
        raise ValueError("Geçersiz kullanıcı dosyası")
    return veri


def kullanicilari_kaydet(kullanicilar):
    with open(KULLANICI_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(kullanicilar, f, ensure_ascii=False, indent=2)


SERBEST_AD = "Serbest Ürün"
SATIS_BASLIK = ["tarih", "saat", "urun", "adet", "birim_fiyat", "tutar",
                "odeme", "nakit", "kart", "kullanici"]


def satis_dosyasini_guncelle():
    """Eski satış kayıtlarını yeni biçime çevirir.
    Ödeme türü olmayanlar 'Nakit', kullanıcısı olmayanlar '-' sayılır."""
    if not os.path.exists(SATIS_DOSYASI):
        return
    with open(SATIS_DOSYASI, newline="", encoding="utf-8") as f:
        satirlar = list(csv.reader(f))
    if not satirlar or satirlar[0] == SATIS_BASLIK:
        return
    baslik = satirlar[0]
    yeni = []
    for s_ in satirlar[1:]:
        if len(s_) < 6:
            continue
        tutar = float(s_[5])
        odeme = s_[6] if "odeme" in baslik and len(s_) > 6 and s_[6] else "Nakit"
        if "kart" in baslik and len(s_) > 8:
            nakit, kart = s_[7], s_[8]
        else:
            nakit = 0.0 if odeme == "Kredi Kartı" else tutar
            kart = round(tutar - nakit, 2)
        kullanici = s_[9] if "kullanici" in baslik and len(s_) > 9 and s_[9] else "-"
        yeni.append(s_[:6] + [odeme, nakit, kart, kullanici])
    with open(SATIS_DOSYASI, "w", newline="", encoding="utf-8") as f:
        yazici = csv.writer(f)
        yazici.writerow(SATIS_BASLIK)
        yazici.writerows(yeni)


class UrunPenceresi(tk.Toplevel):
    """Ürün ekleme / fiyat ve stok güncelleme / silme penceresi."""

    def __init__(self, ana, urunler, stok, degisti):
        super().__init__(ana)
        self.title("Ürünleri Düzenle")
        self.urunler = urunler
        self.stok = stok
        self.degisti = degisti

        self.tablo = ttk.Treeview(self, columns=("urun", "fiyat", "stok"),
                                  show="headings", height=10)
        for kolon, baslik, genislik, hiza in (("urun", "Ürün", 200, "w"),
                                              ("fiyat", "Fiyat (TL)", 100, "e"),
                                              ("stok", "Stok", 80, "e")):
            self.tablo.heading(kolon, text=baslik)
            self.tablo.column(kolon, width=genislik, anchor=hiza)
        self.tablo.grid(row=0, column=0, columnspan=4, padx=10, pady=10)
        self.tablo.bind("<<TreeviewSelect>>", self.secildi)

        self.ad_var = tk.StringVar()
        self.fiyat_var = tk.StringVar()
        self.stok_var = tk.StringVar()
        ttk.Label(self, text="Ürün adı:").grid(row=1, column=0, padx=5, sticky="e")
        ttk.Entry(self, textvariable=self.ad_var, width=18).grid(row=1, column=1)
        ttk.Label(self, text="Fiyat:").grid(row=1, column=2, padx=5, sticky="e")
        ttk.Entry(self, textvariable=self.fiyat_var, width=8).grid(row=1, column=3)
        ttk.Label(self, text="Stok:").grid(row=2, column=0, padx=5, pady=6, sticky="e")
        ttk.Entry(self, textvariable=self.stok_var, width=8).grid(row=2, column=1, sticky="w")
        ttk.Label(self, text="Boş bırakırsan stok takip edilmez.",
                  foreground="gray").grid(row=2, column=2, columnspan=2)

        dugmeler = ttk.Frame(self)
        dugmeler.grid(row=3, column=0, columnspan=4, pady=10)
        ttk.Button(dugmeler, text="Ekle / Güncelle", command=self.kaydet).pack(side="left", padx=4)
        ttk.Button(dugmeler, text="Stok Ekle (+)", command=self.stok_ekle).pack(side="left", padx=4)
        ttk.Button(dugmeler, text="Seçileni Sil", command=self.sil).pack(side="left", padx=4)
        self.yenile()

    def yenile(self):
        self.tablo.delete(*self.tablo.get_children())
        for ad, fiyat in self.urunler.items():
            stok = self.stok.get(ad)
            self.tablo.insert("", "end", iid=ad,
                              values=(ad, f"{fiyat:.2f}", "-" if stok is None else stok))

    def uyar(self, mesaj):
        messagebox.showwarning("Hata", mesaj, parent=self)

    def secildi(self, _olay=None):
        secili = self.tablo.selection()
        if secili:
            ad = secili[0]
            self.ad_var.set(ad)
            self.fiyat_var.set(f"{self.urunler[ad]:.2f}")
            self.stok_var.set(str(self.stok[ad]) if ad in self.stok else "")

    def kaydet(self):
        ad = self.ad_var.get().strip()
        fiyat = sayiya_cevir(self.fiyat_var.get())
        if not ad or fiyat is None or fiyat <= 0:
            self.uyar("Geçerli bir ad ve fiyat girin.")
            return
        stok_metni = self.stok_var.get().strip()
        stok = None
        if stok_metni:
            deger = sayiya_cevir(stok_metni)
            if deger is None or deger < 0 or deger != int(deger):
                self.uyar("Stok, 0 veya daha büyük bir tam sayı olmalı.")
                return
            stok = int(deger)
        self.urunler[ad] = fiyat
        urunleri_kaydet(self.urunler)
        if stok is None:
            self.stok.pop(ad, None)
        else:
            self.stok[ad] = stok
        stoklari_kaydet(self.stok)
        self.yenile()
        self.degisti()

    def stok_ekle(self):
        secili = self.tablo.selection()
        if not secili:
            self.uyar("Önce listeden bir ürün seçin.")
            return
        ad = secili[0]
        adet = simpledialog.askinteger("Stok Ekle", f"{ad} için kaç adet eklensin?",
                                       minvalue=1, maxvalue=100000, parent=self)
        if adet is None:
            return
        self.stok[ad] = self.stok.get(ad, 0) + adet
        stoklari_kaydet(self.stok)
        self.yenile()
        self.stok_var.set(str(self.stok[ad]))
        self.degisti()

    def sil(self):
        secili = self.tablo.selection()
        if not secili:
            return
        if messagebox.askyesno("Sil", f"{secili[0]} silinsin mi?", parent=self):
            del self.urunler[secili[0]]
            urunleri_kaydet(self.urunler)
            if self.stok.pop(secili[0], None) is not None:
                stoklari_kaydet(self.stok)
            self.yenile()
            self.degisti()


class KullaniciPenceresi(tk.Toplevel):
    """Yönetici için kullanıcı ekleme / şifre ve rol güncelleme / silme."""

    ROLLER = (ROL_KASIYER, ROL_YONETICI)

    def __init__(self, ana, aktif_ad):
        super().__init__(ana)
        self.title("Kullanıcılar")
        self.aktif = aktif_ad.lower()
        self.kullanicilar = kullanicilari_yukle()

        self.tablo = ttk.Treeview(self, columns=("ad", "rol"), show="headings", height=8)
        self.tablo.heading("ad", text="Kullanıcı")
        self.tablo.heading("rol", text="Rol")
        self.tablo.column("ad", width=200)
        self.tablo.column("rol", width=110)
        self.tablo.grid(row=0, column=0, columnspan=4, padx=10, pady=10)
        self.tablo.bind("<<TreeviewSelect>>", self.secildi)

        self.ad_var = tk.StringVar()
        self.sifre_var = tk.StringVar()
        self.rol_var = tk.StringVar(value=ROL_KASIYER)
        ttk.Label(self, text="Kullanıcı adı:").grid(row=1, column=0, padx=5, sticky="e")
        ttk.Entry(self, textvariable=self.ad_var, width=16).grid(row=1, column=1)
        ttk.Label(self, text="Şifre:").grid(row=1, column=2, padx=5, sticky="e")
        ttk.Entry(self, textvariable=self.sifre_var, width=14, show="•").grid(
            row=1, column=3, padx=(0, 10))
        ttk.Label(self, text="Rol:").grid(row=2, column=0, padx=5, sticky="e")
        ttk.Combobox(self, textvariable=self.rol_var, values=self.ROLLER,
                     state="readonly", width=14).grid(row=2, column=1, pady=6)
        ttk.Label(self, text="Var olan kullanıcıda şifre boşsa şifre değişmez.",
                  foreground="gray").grid(row=3, column=0, columnspan=4)
        ttk.Button(self, text="Ekle / Güncelle", command=self.kaydet).grid(
            row=4, column=0, columnspan=2, pady=10)
        ttk.Button(self, text="Seçileni Sil", command=self.sil).grid(
            row=4, column=2, columnspan=2, pady=10)
        self.yenile()

    def yenile(self):
        self.tablo.delete(*self.tablo.get_children())
        for anahtar, k in self.kullanicilar.items():
            self.tablo.insert("", "end", iid=anahtar, values=(k["ad"], k["rol"]))

    def secildi(self, _olay=None):
        secili = self.tablo.selection()
        if secili:
            k = self.kullanicilar[secili[0]]
            self.ad_var.set(k["ad"])
            self.rol_var.set(k["rol"])
            self.sifre_var.set("")

    def yonetici_sayisi(self):
        return sum(1 for k in self.kullanicilar.values() if k["rol"] == ROL_YONETICI)

    def uyar(self, mesaj):
        messagebox.showwarning("Hata", mesaj, parent=self)

    def kaydet(self):
        ad = self.ad_var.get().strip()
        sifre = self.sifre_var.get()
        rol = self.rol_var.get()
        if not ad:
            self.uyar("Kullanıcı adı girin.")
            return
        anahtar = ad.lower()
        kayit = self.kullanicilar.get(anahtar)
        if kayit is None:
            hata = sifre_kontrol(sifre)
            if hata:
                self.uyar(hata)
                return
            self.kullanicilar[anahtar] = {"ad": ad, "rol": rol, **sifre_ozeti(sifre)}
        else:
            if (kayit["rol"] == ROL_YONETICI and rol != ROL_YONETICI
                    and self.yonetici_sayisi() == 1):
                self.uyar("Son yönetici, kasiyer yapılamaz.")
                return
            if sifre:
                hata = sifre_kontrol(sifre)
                if hata:
                    self.uyar(hata)
                    return
                kayit.update(sifre_ozeti(sifre))
            kayit["rol"] = rol
        kullanicilari_kaydet(self.kullanicilar)
        self.sifre_var.set("")
        self.yenile()

    def sil(self):
        secili = self.tablo.selection()
        if not secili:
            return
        anahtar = secili[0]
        if anahtar == self.aktif:
            self.uyar("Kendi hesabınızı silemezsiniz.")
            return
        if messagebox.askyesno("Sil", f"{self.kullanicilar[anahtar]['ad']} silinsin mi?",
                               parent=self):
            del self.kullanicilar[anahtar]
            kullanicilari_kaydet(self.kullanicilar)
            self.yenile()


class SifrePenceresi(tk.Toplevel):
    """Kullanıcının kendi şifresini değiştirmesi."""

    def __init__(self, ana, ad):
        super().__init__(ana)
        self.title("Şifremi Değiştir")
        self.anahtar = ad.lower()
        self.eski = tk.StringVar()
        self.yeni = tk.StringVar()
        self.tekrar = tk.StringVar()
        for i, (etiket, var) in enumerate((("Eski şifre:", self.eski),
                                           ("Yeni şifre:", self.yeni),
                                           ("Yeni şifre (tekrar):", self.tekrar))):
            ttk.Label(self, text=etiket).grid(row=i, column=0, padx=10, pady=5, sticky="e")
            ttk.Entry(self, textvariable=var, show="•", width=18).grid(row=i, column=1, padx=10)
        ttk.Button(self, text="Kaydet", command=self.kaydet).grid(
            row=3, column=0, columnspan=2, pady=10)

    def kaydet(self):
        kullanicilar = kullanicilari_yukle()
        kayit = kullanicilar.get(self.anahtar)
        yeni = self.yeni.get()
        if not kayit or not sifre_dogru_mu(self.eski.get(), kayit):
            hata = "Eski şifre yanlış."
        else:
            hata = sifre_kontrol(yeni) or (
                "Yeni şifreler aynı değil." if yeni != self.tekrar.get() else None)
        if hata:
            messagebox.showwarning("Hata", hata, parent=self)
            return
        kayit.update(sifre_ozeti(yeni))
        kullanicilari_kaydet(kullanicilar)
        messagebox.showinfo("Tamam", "Şifre değiştirildi.", parent=self)
        self.destroy()


class RaporPenceresi(tk.Toplevel):
    """Bugünün satış raporu."""

    def __init__(self, ana, kullanici=None):
        super().__init__(ana)
        bugun = datetime.now().strftime("%Y-%m-%d")
        self.title(f"Günlük Rapor - {bugun}" + (f" ({kullanici})" if kullanici else ""))

        adetler, tutarlar, odemeler = {}, {}, {}
        if os.path.exists(SATIS_DOSYASI):
            with open(SATIS_DOSYASI, encoding="utf-8") as f:
                for satir in csv.DictReader(f):
                    if satir["tarih"] == bugun and (
                            kullanici is None or satir.get("kullanici") == kullanici):
                        u = satir["urun"]
                        tutar = float(satir["tutar"])
                        adetler[u] = adetler.get(u, 0) + int(satir["adet"])
                        tutarlar[u] = tutarlar.get(u, 0) + tutar
                        odemeler["Nakit"] = odemeler.get("Nakit", 0) + float(satir["nakit"])
                        odemeler["Kredi Kartı"] = odemeler.get("Kredi Kartı", 0) + float(satir["kart"])

        tablo = ttk.Treeview(self, columns=("urun", "adet", "tutar"),
                             show="headings", height=10)
        for kolon, baslik, genislik in (("urun", "Ürün", 180),
                                        ("adet", "Adet", 80),
                                        ("tutar", "Tutar (TL)", 110)):
            tablo.heading(kolon, text=baslik)
            tablo.column(kolon, width=genislik, anchor="w" if kolon == "urun" else "e")
        for u in adetler:
            tablo.insert("", "end", values=(u, adetler[u], f"{tutarlar[u]:.2f}"))
        tablo.pack(padx=10, pady=10)

        toplam = sum(tutarlar.values())
        metin = f"TOPLAM CİRO: {toplam:.2f} TL" if adetler else "Bugün henüz satış yok."
        ttk.Label(self, text=metin, font=("Helvetica", 16, "bold")).pack(pady=(0, 5))
        if adetler:
            ttk.Label(self, text=f"Nakit: {odemeler.get('Nakit', 0):.2f} TL",
                      font=("Helvetica", 13)).pack()
            ttk.Label(self, text=f"Kredi Kartı: {odemeler.get('Kredi Kartı', 0):.2f} TL",
                      font=("Helvetica", 13)).pack(pady=(0, 10))


class AylikRaporPenceresi(tk.Toplevel):
    """Seçilen ayın ürün ve gün bazında satış raporu."""

    def __init__(self, ana, kullanici=None):
        super().__init__(ana)
        self.title("Aylık Rapor" + (f" ({kullanici})" if kullanici else ""))
        self.satirlar = []
        if os.path.exists(SATIS_DOSYASI):
            with open(SATIS_DOSYASI, encoding="utf-8") as f:
                self.satirlar = [r for r in csv.DictReader(f)
                                 if kullanici is None or r.get("kullanici") == kullanici]
        bu_ay = datetime.now().strftime("%Y-%m")
        aylar = sorted({r["tarih"][:7] for r in self.satirlar} | {bu_ay}, reverse=True)
        self.ay_var = tk.StringVar(value=bu_ay)

        ust = ttk.Frame(self)
        ust.pack(pady=8)
        ttk.Label(ust, text="Ay:").pack(side="left")
        kutu = ttk.Combobox(ust, textvariable=self.ay_var, values=aylar,
                            state="readonly", width=10)
        kutu.pack(side="left", padx=6)
        kutu.bind("<<ComboboxSelected>>", lambda _o: self.goster())

        self.urun_tablo = ttk.Treeview(self, columns=("urun", "adet", "tutar"),
                                       show="headings", height=8)
        for kolon, baslik, genislik in (("urun", "Ürün", 180), ("adet", "Adet", 80),
                                        ("tutar", "Tutar (TL)", 110)):
            self.urun_tablo.heading(kolon, text=baslik)
            self.urun_tablo.column(kolon, width=genislik,
                                   anchor="w" if kolon == "urun" else "e")
        self.urun_tablo.pack(padx=10, pady=(0, 8))

        self.gun_tablo = ttk.Treeview(self, columns=("gun", "tutar"),
                                      show="headings", height=8)
        self.gun_tablo.heading("gun", text="Gün")
        self.gun_tablo.heading("tutar", text="Günlük Ciro (TL)")
        self.gun_tablo.column("gun", width=180)
        self.gun_tablo.column("tutar", width=190, anchor="e")
        self.gun_tablo.pack(padx=10)

        self.ozet = ttk.Label(self, font=("Helvetica", 14, "bold"), justify="center")
        self.ozet.pack(pady=10)
        self.goster()

    def goster(self):
        urunler, gunler, nakit, kart = ay_ozeti(self.satirlar, self.ay_var.get())
        self.urun_tablo.delete(*self.urun_tablo.get_children())
        for ad, (adet, tutar) in sorted(urunler.items(), key=lambda x: -x[1][1]):
            self.urun_tablo.insert("", "end", values=(ad, adet, f"{tutar:.2f}"))
        self.gun_tablo.delete(*self.gun_tablo.get_children())
        for gun, tutar in sorted(gunler.items()):
            self.gun_tablo.insert("", "end", values=(gun, f"{tutar:.2f}"))
        if urunler:
            self.ozet.config(text=f"AYLIK CİRO: {nakit + kart:.2f} TL\n"
                                  f"Nakit: {nakit:.2f} TL   Kredi Kartı: {kart:.2f} TL")
        else:
            self.ozet.config(text="Bu ayda satış yok.")


class GirisEkrani(ttk.Frame):
    """Giriş ekranı. Hiç kullanıcı yoksa ilk yönetici hesabını oluşturtur."""

    def __init__(self, ana, kullanicilar, basarili):
        super().__init__(ana, padding=25)
        self.pack(fill="both", expand=True)
        self.kullanicilar = kullanicilar
        self.basarili = basarili
        self.kurulum = not kullanicilar
        self.hatali = 0
        self.kilitli = False

        ttk.Label(self, text="Ekmek Fırını", font=("Helvetica", 22, "bold")).pack()
        ttk.Label(self, text="İlk kurulum: yönetici hesabı oluşturun" if self.kurulum
                  else "Giriş yapın", font=("Helvetica", 13)).pack(pady=(0, 12))

        self.ad_var = tk.StringVar()
        self.sifre_var = tk.StringVar()
        self.tekrar_var = tk.StringVar()
        self.ad_giris = self.alan("Kullanıcı adı", self.ad_var)
        self.alan("Şifre", self.sifre_var, gizli=True)
        if self.kurulum:
            self.alan("Şifre (tekrar)", self.tekrar_var, gizli=True)

        self.mesaj = ttk.Label(self, text="", foreground="red")
        self.mesaj.pack()
        self.dugme = ttk.Button(self, text="Hesabı Oluştur ve Gir" if self.kurulum else "Giriş",
                                command=self.gonder)
        self.dugme.pack(pady=6, ipadx=20)
        self.ad_giris.focus_set()

    def alan(self, etiket, degisken, gizli=False):
        ttk.Label(self, text=etiket).pack(anchor="w")
        giris = ttk.Entry(self, textvariable=degisken, show="•" if gizli else "")
        giris.pack(fill="x", pady=(0, 8))
        giris.bind("<Return>", lambda _o: self.gonder())
        return giris

    def hata(self, metin):
        self.mesaj.config(text=metin)

    def kilit_ac(self):
        self.kilitli = False
        self.dugme.state(["!disabled"])
        self.hatali = 0
        self.hata("")

    def gonder(self):
        if self.kilitli:
            return
        ad = self.ad_var.get().strip()
        sifre = self.sifre_var.get()

        if self.kurulum:
            hata = ("Kullanıcı adı girin." if not ad else sifre_kontrol(sifre)
                    or ("Şifreler aynı değil." if sifre != self.tekrar_var.get() else None))
            if hata:
                self.hata(hata)
                return
            kayit = {"ad": ad, "rol": ROL_YONETICI, **sifre_ozeti(sifre)}
            kullanicilari_kaydet({ad.lower(): kayit})
            self.basarili(kayit)
            return

        kayit = self.kullanicilar.get(ad.lower())
        if kayit and sifre_dogru_mu(sifre, kayit):
            self.basarili(kayit)
            return
        self.hatali += 1
        self.sifre_var.set("")
        self.hata("Kullanıcı adı veya şifre yanlış.")
        if self.hatali >= 5:  # 5 yanlış denemeden sonra 10 saniye bekletir
            self.kilitli = True
            self.dugme.state(["disabled"])
            self.hata("Çok fazla hatalı deneme. 10 saniye bekleyin.")
            self.after(10000, self.kilit_ac)


class FirinUygulamasi:
    def __init__(self, root, kullanici, cikis):
        self.root = root
        self.kullanici = kullanici
        self.cikis = cikis
        self.yonetici = kullanici["rol"] == ROL_YONETICI
        root.title("Ekmek Fırını Satış")
        self.urunler = urunleri_yukle()
        self.stok = stoklari_yukle()

        # Üst çubuk: kullanıcı bilgisi
        ust = ttk.Frame(root)
        ust.pack(side="top", fill="x", padx=10, pady=(8, 0))
        ttk.Label(ust, text=f"Kullanıcı: {kullanici['ad']} ({kullanici['rol']})",
                  font=("Helvetica", 13, "bold")).pack(side="left")
        ttk.Button(ust, text="Çıkış Yap", command=self.cikis_yap).pack(side="right")
        ttk.Button(ust, text="Şifremi Değiştir",
                   command=lambda: SifrePenceresi(root, kullanici["ad"])).pack(side="right", padx=4)
        if self.yonetici:
            ttk.Button(ust, text="Kullanıcılar",
                       command=lambda: KullaniciPenceresi(root, kullanici["ad"])).pack(side="right", padx=4)

        # anahtar -> {"ad", "adet", "fiyat", "sabit"}; serbest ürünlerin her satırı ayrı anahtardır
        self.sepet = {}
        self.serbest_sayac = 0

        # Sol taraf: ürün butonları
        sol = ttk.LabelFrame(root, text="Ürünler (tıkla, sepete eklensin)")
        sol.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        kap = tk.Frame(sol)
        kap.pack(fill="both", expand=True, padx=5, pady=5)
        self.canvas = tk.Canvas(kap, highlightthickness=0)
        kaydirma = ttk.Scrollbar(kap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=kaydirma.set)
        kaydirma.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.urun_alani = tk.Frame(self.canvas)
        self.urun_pencere = self.canvas.create_window((0, 0), window=self.urun_alani, anchor="nw")
        self.urun_alani.bind("<Configure>", lambda _o: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda o: self.canvas.itemconfigure(
            self.urun_pencere, width=o.width))
        self.canvas.bind("<MouseWheel>", self.tekerlek)
        self.urun_alani.bind("<MouseWheel>", self.tekerlek)

        # Sağ taraf: sepet
        sag = ttk.LabelFrame(root, text="Sepet")
        sag.pack(side="right", fill="both", padx=10, pady=10)

        self.tablo = ttk.Treeview(sag, columns=("urun", "adet", "fiyat", "tutar"),
                                  show="headings", height=8)
        for kolon, baslik, genislik in (("urun", "Ürün", 120), ("adet", "Adet", 50),
                                        ("fiyat", "Fiyat", 70), ("tutar", "Tutar", 80)):
            self.tablo.heading(kolon, text=baslik)
            self.tablo.column(kolon, width=genislik,
                              anchor="w" if kolon == "urun" else "e")
        self.tablo.pack(padx=8, pady=8)
        self.tablo.bind("<Double-1>", self.adet_degistir)
        ttk.Label(sag, text="(Adedi değiştirmek için satıra çift tıkla)").pack()

        satir = ttk.Frame(sag)
        satir.pack(pady=5)
        ttk.Button(satir, text="Seçileni Çıkar", command=self.cikar).pack(side="left", padx=4)
        ttk.Button(satir, text="Sepeti Temizle", command=self.temizle).pack(side="left", padx=4)

        self.toplam_etiket = ttk.Label(sag, text="0.00 TL", font=("Helvetica", 28, "bold"))
        self.toplam_etiket.pack(pady=8)

        odeme = ttk.LabelFrame(sag, text="Ödeme türü")
        odeme.pack(pady=4)
        self.odeme_var = tk.StringVar(value="Nakit")
        for metin in ("Nakit", "Kredi Kartı", "Parçalı"):
            ttk.Radiobutton(odeme, text=metin, value=metin, variable=self.odeme_var,
                            command=self.odeme_degisti).pack(side="left", padx=6, pady=3)

        para = ttk.Frame(sag)
        para.pack()
        self.alinan_etiket = ttk.Label(para, text="Alınan para:")
        self.alinan_etiket.pack(side="left")
        self.alinan_var = tk.StringVar()
        self.alinan_var.trace_add("write", lambda *_: self.para_ustu_hesapla())
        self.alinan_giris = ttk.Entry(para, textvariable=self.alinan_var, width=10)
        self.alinan_giris.pack(side="left", padx=5)
        self.para_ustu_etiket = ttk.Label(sag, text="", font=("Helvetica", 14))
        self.para_ustu_etiket.pack(pady=4)

        ttk.Button(sag, text="SATIŞI TAMAMLA", command=self.tamamla).pack(pady=8, ipadx=20, ipady=6)

        alt = ttk.Frame(sag)
        alt.pack(pady=5)
        ttk.Button(alt, text="Günlük Rapor", command=self.rapor_ac).pack(side="left", padx=4)
        ttk.Button(alt, text="Aylık Rapor", command=self.aylik_rapor_ac).pack(side="left", padx=4)
        if self.yonetici:
            alt2 = ttk.Frame(sag)
            alt2.pack(pady=(0, 5))
            ttk.Button(alt2, text="Ürünleri ve Stoku Düzenle",
                       command=self.urun_duzenle).pack()

        self.urun_butonlarini_yenile()

    # --- Ürün butonları ---
    SUTUN = 5  # ürün düğmelerinin yan yana sütun sayısı

    def tekerlek(self, olay):
        adim = olay.delta if abs(olay.delta) < 120 else olay.delta // 120
        self.canvas.yview_scroll(-adim, "units")

    def urun_butonlarini_yenile(self):
        for w in self.urun_alani.winfo_children():
            w.destroy()
        for sutun in range(self.SUTUN):
            self.urun_alani.grid_columnconfigure(sutun, weight=1, uniform="urun")
        butonlar = []
        for ad, fiyat in self.urunler.items():
            metin, renk = f"{ad}\n{fiyat:.2f} TL", None
            if ad in self.stok:
                kalan = self.stok[ad]
                metin += "\nTükendi" if kalan <= 0 else f"\nStok: {kalan}"
                if kalan <= DUSUK_STOK:
                    renk = "#c0392b"
            butonlar.append((metin, lambda a=ad: self.ekle(a), renk))
        butonlar.append((f"{SERBEST_AD}\n(tutarı gir)", self.serbest_ekle, None))
        for i, (metin, komut, renk) in enumerate(butonlar):
            b = tk.Button(self.urun_alani, text=metin, width=8, height=4,
                          font=("Helvetica", 12), wraplength=95, command=komut)
            if renk:
                b.config(fg=renk)
            b.grid(row=i // self.SUTUN, column=i % self.SUTUN,
                   padx=4, pady=4, sticky="nsew")
            b.bind("<MouseWheel>", self.tekerlek)
        self.canvas.yview_moveto(0)

    def rapor_ac(self):
        # Yönetici tüm satışları, kasiyer yalnızca kendi satışlarını görür
        RaporPenceresi(self.root, None if self.yonetici else self.kullanici["ad"])

    def aylik_rapor_ac(self):
        AylikRaporPenceresi(self.root, None if self.yonetici else self.kullanici["ad"])

    def cikis_yap(self):
        if self.sepet and not messagebox.askyesno(
                "Çıkış", "Sepette ürün var, çıkarsanız sepet silinir. Çıkılsın mı?"):
            return
        self.cikis()

    def urun_duzenle(self):
        UrunPenceresi(self.root, self.urunler, self.stok, self.urunler_degisti)

    def urunler_degisti(self):
        yeni = {}
        for k, o in self.sepet.items():
            if not o["sabit"]:
                yeni[k] = o
            elif o["ad"] in self.urunler:
                o["fiyat"] = self.urunler[o["ad"]]
                yeni[k] = o
        self.sepet = yeni
        self.urun_butonlarini_yenile()
        self.sepeti_yenile()

    # --- Sepet işlemleri ---
    def toplam(self):
        return sum(o["adet"] * o["fiyat"] for o in self.sepet.values())

    def ekle(self, ad):
        if ad in self.sepet:
            self.sepet[ad]["adet"] += 1
        else:
            self.sepet[ad] = {"ad": ad, "adet": 1,
                              "fiyat": self.urunler[ad], "sabit": True}
        self.sepeti_yenile()

    def serbest_ekle(self):
        metin = simpledialog.askstring(SERBEST_AD, "Tutar (TL):", parent=self.root)
        if metin is None:
            return
        tutar = sayiya_cevir(metin)
        if tutar is None or tutar <= 0:
            messagebox.showwarning("Hata", "Geçerli bir tutar girin.")
            return
        self.serbest_sayac += 1
        self.sepet[f"serbest-{self.serbest_sayac}"] = {
            "ad": SERBEST_AD, "adet": 1, "fiyat": round(tutar, 2), "sabit": False}
        self.sepeti_yenile()

    def cikar(self):
        for ad in self.tablo.selection():
            self.sepet.pop(ad, None)
        self.sepeti_yenile()

    def temizle(self):
        self.sepet.clear()
        self.alinan_var.set("")
        self.odeme_var.set("Nakit")
        self.odeme_degisti()
        self.sepeti_yenile()

    def adet_degistir(self, olay):
        anahtar = self.tablo.identify_row(olay.y)
        if not anahtar:
            return
        ad = self.sepet[anahtar]["ad"]
        yeni = simpledialog.askinteger("Adet", f"{ad} kaç adet?",
                                       initialvalue=self.sepet[anahtar]["adet"],
                                       minvalue=0, maxvalue=10000, parent=self.root)
        if yeni is None:
            return
        if yeni == 0:
            del self.sepet[anahtar]
        else:
            self.sepet[anahtar]["adet"] = yeni
        self.sepeti_yenile()

    def sepeti_yenile(self):
        self.tablo.delete(*self.tablo.get_children())
        for anahtar, o in self.sepet.items():
            self.tablo.insert("", "end", iid=anahtar,
                              values=(o["ad"], o["adet"], f"{o['fiyat']:.2f}",
                                      f"{o['adet'] * o['fiyat']:.2f}"))
        self.toplam_etiket.config(text=f"{self.toplam():.2f} TL")
        self.para_ustu_hesapla()

    def odeme_degisti(self):
        tur = self.odeme_var.get()
        self.alinan_var.set("")
        if tur == "Kredi Kartı":
            self.alinan_giris.state(["disabled"])
        else:
            self.alinan_giris.state(["!disabled"])
        self.alinan_etiket.config(
            text="Nakit kısmı:" if tur == "Parçalı" else "Alınan para:")
        self.para_ustu_hesapla()

    def para_ustu_hesapla(self):
        tur = self.odeme_var.get()
        alinan = sayiya_cevir(self.alinan_var.get())
        if tur == "Parçalı" and alinan is not None:
            if 0 < alinan < self.toplam():
                self.para_ustu_etiket.config(
                    text=f"Kredi kartı: {self.toplam() - alinan:.2f} TL")
            else:
                self.para_ustu_etiket.config(text="Nakit, 0 ile toplam arasında olmalı")
        elif tur != "Nakit" or alinan is None:
            self.para_ustu_etiket.config(text="")
        elif alinan < self.toplam():
            self.para_ustu_etiket.config(text=f"Eksik: {self.toplam() - alinan:.2f} TL")
        else:
            self.para_ustu_etiket.config(text=f"Para üstü: {alinan - self.toplam():.2f} TL")

    # --- Satışı kaydet ---
    def tamamla(self):
        if not self.sepet:
            messagebox.showinfo("Sepet boş", "Önce ürün ekleyin.")
            return
        toplam = round(self.toplam(), 2)
        odeme = self.odeme_var.get()
        alinan = sayiya_cevir(self.alinan_var.get())

        if odeme == "Nakit":
            nakit_toplam = toplam
        elif odeme == "Kredi Kartı":
            nakit_toplam = 0.0
        else:  # Parçalı
            if alinan is None or not 0 < alinan < toplam:
                messagebox.showwarning(
                    "Parçalı ödeme",
                    "Nakit kısmını 0 ile toplam tutar arasında girin.\n"
                    "Kalan tutar kredi kartından alınır.")
                return
            nakit_toplam = round(alinan, 2)

        eksikler = [f"{o['ad']} (stokta {self.stok[o['ad']]}, sepette {o['adet']})"
                    for o in self.sepet.values()
                    if o["sabit"] and o["ad"] in self.stok and o["adet"] > self.stok[o["ad"]]]
        if eksikler and not messagebox.askyesno(
                "Stok yetersiz",
                "Stok yetersiz:\n" + "\n".join(eksikler) + "\n\nYine de satış yapılsın mı?"):
            return

        yeni_dosya = (not os.path.exists(SATIS_DOSYASI)
                      or os.path.getsize(SATIS_DOSYASI) == 0)
        an = datetime.now()
        kalan_nakit = nakit_toplam
        satirlar = list(self.sepet.values())
        with open(SATIS_DOSYASI, "a", newline="", encoding="utf-8") as f:
            yazici = csv.writer(f)
            if yeni_dosya:
                yazici.writerow(SATIS_BASLIK)
            for i, o in enumerate(satirlar):
                ad, adet, fiyat = o["ad"], o["adet"], o["fiyat"]
                tutar = round(adet * fiyat, 2)
                # Nakit kısmı satırlara orantılı dağıtılır; son satır farkı alır
                if i == len(satirlar) - 1:
                    nakit = round(kalan_nakit, 2)
                else:
                    nakit = round(tutar * nakit_toplam / toplam, 2)
                    kalan_nakit -= nakit
                yazici.writerow([an.strftime("%Y-%m-%d"), an.strftime("%H:%M:%S"),
                                 ad, adet, fiyat, tutar, odeme,
                                 nakit, round(tutar - nakit, 2), self.kullanici["ad"]])

        stok_degisti = False
        for o in self.sepet.values():
            if o["sabit"] and o["ad"] in self.stok:
                self.stok[o["ad"]] = max(0, self.stok[o["ad"]] - o["adet"])
                stok_degisti = True
        if stok_degisti:
            stoklari_kaydet(self.stok)

        mesaj = f"Satış kaydedildi ({odeme}).\nToplam: {toplam:.2f} TL"
        if odeme == "Parçalı":
            mesaj += (f"\nNakit: {nakit_toplam:.2f} TL"
                      f"\nKredi kartı: {toplam - nakit_toplam:.2f} TL")
        elif odeme == "Nakit" and alinan is not None and alinan >= toplam:
            mesaj += f"\nPara üstü: {alinan - toplam:.2f} TL"
        messagebox.showinfo("Tamam", mesaj)
        self.temizle()
        if stok_degisti:
            self.urun_butonlarini_yenile()


class Oturum:
    """Giriş ekranı ile ana ekran arasında geçişi yönetir."""

    def __init__(self, root):
        self.root = root
        self.giris_goster()

    def temizle(self):
        for w in self.root.winfo_children():
            w.destroy()

    def giris_goster(self):
        try:
            kullanicilar = kullanicilari_yukle()
        except ValueError:
            messagebox.showerror(
                "Hata", "kullanicilar.json dosyası bozuk.\n"
                "Dosyayı yedekleyip silerseniz ilk kurulum yeniden başlar.")
            self.root.destroy()
            return
        self.temizle()
        self.root.title("Ekmek Fırını - Giriş")
        self.root.geometry("380x340")
        GirisEkrani(self.root, kullanicilar, self.giris_basarili)

    def giris_basarili(self, kullanici):
        self.temizle()
        self.root.geometry("1080x700")
        FirinUygulamasi(self.root, kullanici, self.giris_goster)


if __name__ == "__main__":
    satis_dosyasini_guncelle()
    kok = tk.Tk()
    Oturum(kok)
    kok.mainloop()
