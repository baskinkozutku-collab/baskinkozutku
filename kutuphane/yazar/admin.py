from django.contrib import admin
from .models import Yazar


@admin.register(Yazar)
class YazarAdmin(admin.ModelAdmin):
    list_display = ("ad_soyad", "ulke", "dogum_tarihi")
    list_filter = ("ulke",)
    search_fields = ("ad_soyad", "biyografi")
