from django.db import models


class Yazar(models.Model):
    ad_soyad = models.CharField(max_length=255, verbose_name="Ad Soyad")
    biyografi = models.TextField(verbose_name="Biyografi")
    dogum_tarihi = models.DateField(verbose_name="Doğum Tarihi")
    ulke = models.CharField(max_length=100, verbose_name="Ülke")

    class Meta:
        verbose_name = "Yazar"
        verbose_name_plural = "Yazarlar"
        ordering = ["ad_soyad"]

    def __str__(self):
        return self.ad_soyad
