from django.urls import path
from . import views

urlpatterns = [
    path("kitaplar/", views.kitap_listesi, name="kitap_listesi"),
    path("kitap/<int:id>/", views.kitap_detay, name="kitap_detay"),
]
