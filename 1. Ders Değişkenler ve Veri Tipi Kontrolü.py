# =====================================================================
# PROJE: E-Ticaret Veri Kazıma, ETL Pipeline ve Görsel Analiz Sistemi
# Teknolojiler: Python, BeautifulSoup, Pandas, SQLite, Seaborn
# =====================================================================

import re
import sqlite3
import requests
from bs4 import BeautifulSoup
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


class KitapDataPipeline:

    def __init__(self, db_name="kitaplar_veritabani.db"):
        self.db_name = db_name
        self.base_url = "http://books.toscrape.com/catalogue/page-{}.html"

    def extract(self, sayfa_sayisi=2):
        """Web sitesinden ham verileri çeker."""
        print("1/4 [EXTRACT] Web kazıma başlatıldı...")
        ham_veriler = []

        for sayfa in range(1, sayfa_sayisi + 1):
            cevap = requests.get(self.base_url.format(sayfa))
            soup = BeautifulSoup(cevap.text, "html.parser")
            kitaplar = soup.find_all("article", class_="product_pod")

            for k in kitaplar:
                ham_veriler.append({
                    "baslik": k.h3.a["title"],
                    "fiyat_text": k.find("p", class_="price_color").text,
                })

        print(f" -> Toplam {len(ham_veriler)} ürün verisi çekildi.")
        return ham_veriler

    def transform(self, ham_veriler):
        """Veri temizleme ve tip dönüştürme işlemlerini yapar."""
        print("\n2/4 [TRANSFORM] Veriler temizleniyor...")
        islenmis_veriler = []

        for item in ham_veriler:
            # Sadece sayı ve noktayı tutuyoruz (Regex)
            temiz_fiyat = float(re.sub(r"[^\d.]", "", item["fiyat_text"]))
            islenmis_veriler.append(
                {"Kitap_Adi": item["baslik"], "Fiyat_GBP": temiz_fiyat}
            )

        df = pd.DataFrame(islenmis_veriler)
        print(
            f" -> Veri temizlendi. Ortalama Fiyat: {df['Fiyat_GBP'].mean():.2f} GBP"
        )
        return df

    def load(self, df):
        """Temizlenmiş veriyi SQLite ve Excel ortamına kaydeder."""
        print("\n3/4 [LOAD] Veritabanı ve Excel güncelleniyor...")
        df.to_excel("temiz_kitaplar.xlsx", index=False)

        conn = sqlite3.connect(self.db_name)
        df.to_sql("kitaplar", conn, if_exists="replace", index=False)
        conn.close()
        print(f" -> Veriler '{self.db_name}' ve 'temiz_kitaplar.xlsx'e yazıldı.")

    def visualize(self):
        """Veritabanından canlı SQL sorgusu ile veri çekip grafik çizer."""
        print("\n4/4 [VISUALIZE] Görsel analiz raporu üretiliyor...")
        sns.set_theme(style="whitegrid")
        conn = sqlite3.connect(self.db_name)

        sql_segment = """
        SELECT 
            CASE 
                WHEN Fiyat_GBP >= 40 THEN 'Pahali (40+ GBP)'
                WHEN Fiyat_GBP BETWEEN 20 AND 39.99 THEN 'Orta (20-40 GBP)'
                ELSE 'Ucuz (<20 GBP)'
            END AS Fiyat_Kategorisi,
            COUNT(*) AS Kitap_Sayisi,
            ROUND(AVG(Fiyat_GBP), 2) AS Ort_Fiyat
        FROM kitaplar
        GROUP BY Fiyat_Kategorisi
        ORDER BY Ort_Fiyat DESC
        """

        df_ozet = pd.read_sql_query(sql_segment, conn)
        df_tum = pd.read_sql_query("SELECT * FROM kitaplar", conn)
        conn.close()

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        # Sütun Grafiği
        sns.barplot(
            data=df_ozet,
            x="Fiyat_Kategorisi",
            y="Kitap_Sayisi",
            palette="Blues_d",
            ax=axes[0],
        )
        axes[0].set_title(
            "Fiyat Segmentlerine Göre Kitap Sayısı",
            fontsize=12,
            fontweight="bold",
        )

        # Dağılım Grafiği
        sns.histplot(
            df_tum["Fiyat_GBP"], kde=True, color="teal", bins=10, ax=axes[1]
        )
        axes[1].set_title(
            "Fiyat Dağılımı (Histogram + KDE)", fontsize=12, fontweight="bold"
        )

        plt.tight_layout()
        plt.savefig("kitap_fiyat_analizi.png", dpi=300)
        print(" -> Grafik 'kitap_fiyat_analizi.png' olarak kaydedildi.")
        plt.show()


# Pipeline Çalıştırma
if __name__ == "__main__":
    pipeline = KitapDataPipeline()
    ham_data = pipeline.extract(sayfa_sayisi=2)
    clean_df = pipeline.transform(ham_data)
    pipeline.load(clean_df)
    pipeline.visualize()