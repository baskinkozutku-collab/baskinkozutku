from django.shortcuts import render, get_object_or_404
from .models import Kitap


def kitap_listesi(request):
    kitaplar = Kitap.objects.all()
    return render(request, "kitap/index.html", {"kitaplar": kitaplar})


def kitap_detay(request, id):
    kitap = get_object_or_404(Kitap, pk=id)
    return render(request, "kitap/detail.html", {"kitap": kitap})
