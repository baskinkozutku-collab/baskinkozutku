from django.db import models


class Kitap(models.Model):
    kitap_adi = models.CharField(max_length=255, verbose_name="Kitap Adı")
    aciklama = models.TextField(verbose_name="Açıklama")
    yayin_tarihi = models.DateField(verbose_name="Yayın Tarihi")
    sayfa_sayisi = models.IntegerField(verbose_name="Sayfa Sayısı")
    kapak_resmi = models.ImageField(
        upload_to="kapaklar/", blank=True, null=True, verbose_name="Kapak Resmi"
    )

    class Meta:
        verbose_name = "Kitap"
        verbose_name_plural = "Kitaplar"
        ordering = ["kitap_adi"]

    def __str__(self):
        return self.kitap_adi
