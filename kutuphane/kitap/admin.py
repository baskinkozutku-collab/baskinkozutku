from django.contrib import admin
from .models import Kitap


@admin.register(Kitap)
class KitapAdmin(admin.ModelAdmin):
    list_display = ("kitap_adi", "yayin_tarihi", "sayfa_sayisi")
    list_filter = ("yayin_tarihi",)
    search_fields = ("kitap_adi", "aciklama")
