from django.shortcuts import render, get_object_or_404
from .models import Yazar


def yazar_listesi(request):
    yazarlar = Yazar.objects.all()
    return render(request, "yazar/index.html", {"yazarlar": yazarlar})


def yazar_detay(request, id):
    yazar = get_object_or_404(Yazar, pk=id)
    return render(request, "yazar/detail.html", {"yazar": yazar})
